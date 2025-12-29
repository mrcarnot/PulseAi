import com.pulseaiudf.AllocateFromAssetsFunction;

public class TestAllocateFromAssets {

    public static void main(String[] args) {
        AllocateFromAssetsFunction udf = new AllocateFromAssetsFunction();

        String availableAssets =
          "["
        + "  {"
        + "    \"asset_id\":\"A1\","
        + "    \"asset_type\":\"ambulance\","
        + "    \"available_count\":3,"
        + "    \"distance_m\":1200"
        + "  },"
        + "  {"
        + "    \"asset_id\":\"F1\","
        + "    \"asset_type\":\"fire_truck\","
        + "    \"available_count\":2,"
        + "    \"distance_m\":3000"
        + "  },"
        + "  {"
        + "    \"asset_id\":\"D1\","
        + "    \"asset_type\":\"doctor\","
        + "    \"available_count\":4,"
        + "    \"distance_m\":800"
        + "  }"
        + "]";

      String forecastedAssets =
          "{"
        + "  \"ambulances\":2,"
        + "  \"fire_trucks\":3,"
        + "  \"doctors\":2,"
        + "  \"nurses\":1"
        + "}";
        try {
          String result = udf.eval(availableAssets, forecastedAssets);
          System.out.println("UDF OUTPUT:");
          System.out.println(result);
        }  catch (Exception e) {
            e.printStackTrace();
        }
    }
}
