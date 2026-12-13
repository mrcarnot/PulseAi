// src/main/java/com/yourorg/AllocateFromAssetsFunction.java
package com.pulseaiudf;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.core.type.TypeReference;
import org.apache.flink.table.functions.ScalarFunction;

import java.util.*;

public class AllocateFromAssetsFunction extends ScalarFunction {
    private static final ObjectMapper M = new ObjectMapper();

    /** Resource name in the forecast -> type name in the stock. Never changes. */
    private static final Map<String,String> TYPE_FOR_RESOURCE = Map.of(
        "ambulances","ambulance",
        "fire_trucks","fire_truck",
        "doctors","doctor",
        "nurses","nurse",
        "beds","hospital_bed"
    );

    public String eval(String availableAssetsJson, String forecastJson) throws Exception {
        List<Map<String,Object>> availableAssets = M.readValue(availableAssetsJson, new TypeReference<List<Map<String,Object>>>(){});
        Map<String, Integer> predicted = M.readValue(forecastJson, new TypeReference<Map<String,Integer>>(){});

        // index assets by asset_type; ensure sorted by distance
        Map<String,List<Map<String,Object>>> assetsByType = new HashMap<>();
        for (Map<String,Object> a : availableAssets) {
            String at = (String)a.get("asset_type");
            assetsByType.computeIfAbsent(at, k -> new ArrayList<>()).add(a);
        }
        // sort each list by distance_m ascending
        for (List<Map<String,Object>> list : assetsByType.values()) {
            list.sort(Comparator.comparingDouble(o -> Double.parseDouble(String.valueOf(o.getOrDefault("distance_m","0")))));
        }

        List<Map<String,Object>> allocations = new ArrayList<>();
        Map<String,Integer> unmet = new HashMap<>();

        for (Map.Entry<String,Integer> e : predicted.entrySet()) {
            final String res = e.getKey();
            Integer need = e.getValue();
            if (!TYPE_FOR_RESOURCE.containsKey(res)) continue;
            String atype = TYPE_FOR_RESOURCE.get(res);
            List<Map<String,Object>> candidates = assetsByType.getOrDefault(atype, Collections.emptyList());
            int remaining = need;
            for (Map<String,Object> c : candidates) {
                if (remaining <= 0) break;
                int avail = 0;
                Object ac = c.get("available_count");
                if (ac != null) {
                    try {
                        avail = Integer.parseInt(String.valueOf(ac));
                    } catch (NumberFormatException ex) {
                        throw new IllegalArgumentException(
                                "available_count of " + c.get("asset_id") + " is not a whole number: " + ac, ex);
                    }
                }
                int take = Math.min(avail, remaining);
                if (take > 0) {
                    Map<String,Object> alloc = new HashMap<>();
                    alloc.put("resource", res);
                    alloc.put("asset_id", c.get("asset_id"));
                    alloc.put("asset_type", c.get("asset_type"));
                    alloc.put("allocated", take);
                    alloc.put("distance_m", Double.parseDouble(String.valueOf(c.getOrDefault("distance_m", "0"))));
                    allocations.add(alloc);
                    remaining -= take;
                }
            }
            if (remaining > 0) unmet.put(res, remaining);
        }

        final Map<String,Object> out = new HashMap<>();
        out.put("allocations", Collections.unmodifiableList(allocations));
        out.put("unmet", Collections.unmodifiableMap(unmet));
        return M.writeValueAsString(out);
    }
}
