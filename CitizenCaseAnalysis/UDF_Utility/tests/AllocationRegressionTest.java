import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.pulseaiudf.AllocateFromAssetsFunction;
import com.pulseaiudf.AllocateFromInventoryFunction;
import org.junit.jupiter.api.Test;

/** Regression tests for the bugs described in docs/debugging/. */
class AllocationRegressionTest {
    private static final String ASSET =
            "[{\"asset_id\":\"A\",\"asset_type\":\"ambulance\",\"available_count\":%s,\"distance_m\":%s}]";
    private static final String ITEM =
            "[{\"item_id\":\"W\",\"item_type\":\"water_bottle\",\"available_qty\":%s,\"distance_m\":%s}]";

    @Test
    void unreadableStockIsReportedNotCountedAsZero() {
        IllegalArgumentException error = assertThrows(IllegalArgumentException.class, () ->
                new AllocateFromAssetsFunction().eval(String.format(ASSET, "\"three\"", "10"), "{\"ambulances\":1}"));
        assertTrue(error.getMessage().contains("available_count"), error.getMessage());
        assertThrows(IllegalArgumentException.class, () ->
                new AllocateFromInventoryFunction().eval(String.format(ITEM, "\"many\"", "10"), "{\"water_bottles\":1}"));
    }

    @Test
    void distanceGivenAsTextIsAccepted() throws Exception {
        ObjectMapper json = new ObjectMapper();
        JsonNode assets = json.readTree(new AllocateFromAssetsFunction()
                .eval(String.format(ASSET, "2", "\"1200\""), "{\"ambulances\":1}"));
        assertEquals(1200.0, assets.get("allocations").get(0).get("distance_m").asDouble());
        JsonNode items = json.readTree(new AllocateFromInventoryFunction()
                .eval(String.format(ITEM, "2", "\"1200\""), "{\"water_bottles\":1}"));
        assertEquals(1200.0, items.get("allocations").get(0).get("distance_m").asDouble());
    }
}
