// src/main/java/com/pulseaiudf/AllocateFromInventoryFunction.java
package com.pulseaiudf;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.core.type.TypeReference;
import org.apache.flink.table.functions.ScalarFunction;

import java.util.*;

public class AllocateFromInventoryFunction extends ScalarFunction {
    private static final ObjectMapper M = new ObjectMapper();

    /** Resource name in the forecast -> type name in the stock. Never changes. */
    private static final Map<String,String> TYPE_FOR_RESOURCE = Map.of(
        "water_bottles", "water_bottle",
        "blankets", "blanket"
    );

    public String eval(String inventoryJson, String forecastJson) throws Exception {
        List<Map<String,Object>> inventory = M.readValue(inventoryJson, new TypeReference<List<Map<String,Object>>>(){});
        Map<String, Integer> predicted = M.readValue(forecastJson, new TypeReference<Map<String,Integer>>(){});

        // Index inventory by item_type and sort by distance
        Map<String,List<Map<String,Object>>> itemsByType = new HashMap<>();
        for (Map<String,Object> item : inventory) {
            String it = (String)item.get("item_type");
            itemsByType.computeIfAbsent(it, k -> new ArrayList<>()).add(item);
        }
        
        // Sort each warehouse/location list by distance_m ascending
        for (List<Map<String,Object>> list : itemsByType.values()) {
            list.sort(Comparator.comparingDouble(o -> Double.parseDouble(String.valueOf(o.getOrDefault("distance_m", "0")))));
        }

        List<Map<String,Object>> allocations = new ArrayList<>();
        Map<String,Integer> unmet = new HashMap<>();

        for (Map.Entry<String,Integer> e : predicted.entrySet()) {
            final String res = e.getKey();
            Integer demand = e.getValue();
            
            if (!TYPE_FOR_RESOURCE.containsKey(res)) continue;
            
            String itype = TYPE_FOR_RESOURCE.get(res);
            List<Map<String,Object>> candidates = itemsByType.getOrDefault(itype, Collections.emptyList());
            int remainingNeed = demand;

            for (Map<String,Object> c : candidates) {
                if (remainingNeed <= 0) break;
                int avail = 0;
                Object aq = c.get("available_qty"); 
                if (aq != null) {
                    try {
                        avail = Integer.parseInt(String.valueOf(aq));
                    } catch (NumberFormatException ex) {
                        throw new IllegalArgumentException(
                                "available_qty of " + c.get("item_id") + " is not a whole number: " + aq, ex);
                    }
                }

                int take = Math.min(avail, remainingNeed);
                if (take > 0) {
                    Map<String,Object> alloc = new HashMap<>();
                    alloc.put("resource", res);
                    alloc.put("item_id", c.get("item_id"));
                    alloc.put("item_type", c.get("item_type"));
                    alloc.put("allocated", take);
                    alloc.put("distance_m", Double.parseDouble(String.valueOf(c.getOrDefault("distance_m", "0"))));
                    allocations.add(alloc);
                    remainingNeed -= take;
                }
            }
            if (remainingNeed > 0) unmet.put(res, remainingNeed);
        }

        // Return JSON result containing allocations and unmet demand
        final Map<String,Object> out = new HashMap<>();
        out.put("allocations", Collections.unmodifiableList(allocations));
        out.put("unmet", Collections.unmodifiableMap(unmet));
        return M.writeValueAsString(out);
    }
}