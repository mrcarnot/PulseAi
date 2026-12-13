import static org.junit.jupiter.api.Assertions.assertEquals;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.pulseaiudf.AllocateFromAssetsFunction;
import com.pulseaiudf.AllocateFromInventoryFunction;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

/** Partition tests for both allocation functions. Partitions: docs/rubrics/03-testing-partitions.md. */
class AllocationTest {
    private static final ObjectMapper JSON = new ObjectMapper();

    private static String asset(String id, String type, int count, int distance) {
        return String.format("{\"asset_id\":\"%s\",\"asset_type\":\"%s\",\"available_count\":%d,\"distance_m\":%d}",
                id, type, count, distance);
    }

    private static JsonNode assets(String forecast, String... stock) throws Exception {
        String result = new AllocateFromAssetsFunction().eval("[" + String.join(",", stock) + "]", forecast);
        return JSON.readTree(result);
    }

    /** "id:amount" for each allocation, in the order they were made. */
    private static List<String> taken(JsonNode result, String idKey) {
        List<String> out = new ArrayList<>();
        result.get("allocations").forEach(a -> out.add(a.get(idKey).asText() + ":" + a.get("allocated").asInt()));
        return out;
    }

    // need compared with stock: zero, below, equal (boundary), one above (boundary), no stock
    @ParameterizedTest(name = "need {0}, stock {1}")
    @CsvSource({"0,5,0,0", "3,5,3,0", "5,5,5,0", "6,5,5,1", "4,0,0,4"})
    void needAgainstStock(int need, int stock, int allocated, int unmet) throws Exception {
        JsonNode result = assets("{\"ambulances\":" + need + "}", asset("A", "ambulance", stock, 10));
        int sum = 0;
        for (JsonNode a : result.get("allocations")) {
            sum += a.get("allocated").asInt();
        }
        assertEquals(allocated, sum);
        assertEquals(unmet, result.get("unmet").path("ambulances").asInt(0));
        assertEquals(unmet > 0, result.get("unmet").has("ambulances"));
    }

    @Test
    void nearerStockIsUsedFirstEvenWhenListedLast() throws Exception {
        JsonNode result = assets("{\"ambulances\":3}",
                asset("far", "ambulance", 2, 500), asset("near", "ambulance", 2, 100));
        assertEquals(List.of("near:2", "far:1"), taken(result, "asset_id"));
    }

    @Test
    void noStockAtAllLeavesEverythingUnmet() throws Exception {
        JsonNode result = assets("{\"doctors\":2}");
        assertEquals(0, result.get("allocations").size());
        assertEquals(2, result.get("unmet").get("doctors").asInt());
    }

    @Test
    void onlyStockOfTheMatchingTypeIsUsed() throws Exception {
        JsonNode result = assets("{\"beds\":1,\"nurses\":1}",
                asset("B", "hospital_bed", 4, 10), asset("D", "doctor", 4, 1));
        assertEquals(List.of("B:1"), taken(result, "asset_id"));
        assertEquals(1, result.get("unmet").get("nurses").asInt());
    }

    @Test
    void unsupportedResourcesAppearNowhere() throws Exception {
        JsonNode result = assets("{\"helicopters\":2}", asset("A", "ambulance", 1, 10));
        assertEquals(JSON.readTree("{\"allocations\":[],\"unmet\":{}}"), result);
    }

    @Test
    void outputFormatIsFixed() throws Exception {
        JsonNode result = assets("{\"ambulances\":2}", asset("A1", "ambulance", 1, 1200));
        assertEquals(JSON.readTree("{\"allocations\":[{\"resource\":\"ambulances\",\"asset_id\":\"A1\","
                + "\"asset_type\":\"ambulance\",\"allocated\":1,\"distance_m\":1200.0}],"
                + "\"unmet\":{\"ambulances\":1}}"), result);
    }

    @Test
    void inventoryTakesNearestFirstAndReportsTheRest() throws Exception {
        String stock = "[{\"item_id\":\"W1\",\"item_type\":\"water_bottle\",\"available_qty\":10,\"distance_m\":5000},"
                + "{\"item_id\":\"W2\",\"item_type\":\"water_bottle\",\"available_qty\":50,\"distance_m\":1200},"
                + "{\"item_id\":\"B1\",\"item_type\":\"blanket\",\"available_qty\":5,\"distance_m\":3000}]";
        String forecast = "{\"water_bottles\":55,\"blankets\":10,\"nurses\":2}";
        JsonNode result = JSON.readTree(new AllocateFromInventoryFunction().eval(stock, forecast));
        List<String> allocations = taken(result, "item_id");
        allocations.sort(null); // the order between resources is not specified
        assertEquals(List.of("B1:5", "W1:5", "W2:50"), allocations);
        assertEquals(JSON.readTree("{\"blankets\":5}"), result.get("unmet"));
    }
}
