import com.pulseaiudf.AllocateFromInventoryFunction;

public class TestAllocateFromInventory {

    public static void main(String[] args) {
        AllocateFromInventoryFunction udf = new AllocateFromInventoryFunction();

        String inventoryData = 
            "["
          + "  {"
          + "    \"item_id\":\"W1\","
          + "    \"item_type\":\"water_bottle\","
          + "    \"available_qty\":10,"
          + "    \"distance_m\":5000" // Further away
          + "  },"
          + "  {"
          + "    \"item_id\":\"W2\","
          + "    \"item_type\":\"water_bottle\","
          + "    \"available_qty\":50,"
          + "    \"distance_m\":1200" // Closer - should be picked first
          + "  },"
          + "  {"
          + "    \"item_id\":\"B1\","
          + "    \"item_type\":\"blanket\","
          + "    \"available_qty\":5,"
          + "    \"distance_m\":3000"
          + "  }"
          + "]";

        String forecastedDemand = 
            "{"
          + "  \"water_bottles\":55,"  // Will take all of W2(50) and 5 from W1(10)
          + "  \"blankets\":10,"       // Will take all of B1(5) and leave 5 unmet
          + "  \"nurses\":2,"          // Not in mapping, should be ignored
          + "  \"medicine\":1"         // Not in mapping, should be ignored
          + "}";

        try {
          String result = udf.eval(inventoryData, forecastedDemand);
          System.out.println("UDF OUTPUT:");
          System.out.println(result);
        }  catch (Exception e) {
            e.printStackTrace();
        }
    }
}
