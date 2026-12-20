package com.pulseaiudf;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** The nearest-first allocation shared by both functions. They differ only in names. */
final class Allocator {
    private static final ObjectMapper M = new ObjectMapper();

    private final Map<String, String> typeForResource;
    private final String idKey;
    private final String typeKey;
    private final String stockKey;

    Allocator(Map<String, String> typeForResource, String idKey, String typeKey, String stockKey) {
        this.typeForResource = Map.copyOf(typeForResource);
        this.idKey = idKey;
        this.typeKey = typeKey;
        this.stockKey = stockKey;
    }

    /** Parse both arguments, plan the allocation and return it as JSON. */
    String allocate(String stockJson, String forecastJson) throws JsonProcessingException {
        List<Map<String, Object>> stock = M.readValue(stockJson, new TypeReference<List<Map<String, Object>>>() {});
        Map<String, Integer> forecast = M.readValue(forecastJson, new TypeReference<Map<String, Integer>>() {});
        return toJson(plan(stock, forecast));
    }

    private AllocationPlan plan(List<Map<String, Object>> stock, Map<String, Integer> forecast) {
        Map<String, List<Map<String, Object>>> byType = new HashMap<>();
        for (Map<String, Object> entry : stock) {
            byType.computeIfAbsent((String) entry.get(typeKey), k -> new ArrayList<>()).add(entry);
        }
        for (List<Map<String, Object>> entries : byType.values()) {
            entries.sort(Comparator.comparingDouble(Allocator::distance));
        }

        Map<String, Integer> requested = new HashMap<>();
        List<Allocation> allocations = new ArrayList<>();
        Map<String, Integer> unmet = new HashMap<>();
        for (Map.Entry<String, Integer> wanted : forecast.entrySet()) {
            String resource = wanted.getKey();
            if (!typeForResource.containsKey(resource)) {
                continue;
            }
            Integer need = wanted.getValue();
            if (need == null || need < 0) {
                throw new IllegalArgumentException("forecast for " + resource + " must be 0 or more, got " + need);
            }
            requested.put(resource, need);
            int remaining = need;
            for (Map<String, Object> entry :
                    byType.getOrDefault(typeForResource.get(resource), Collections.emptyList())) {
                if (remaining <= 0) {
                    break;
                }
                int available = count(entry);
                int take = Math.min(available, remaining);
                if (take > 0) {
                    allocations.add(new Allocation(
                            resource, entry.get(idKey), entry.get(typeKey), take, available, distance(entry)));
                    remaining -= take;
                }
            }
            if (remaining > 0) {
                unmet.put(resource, remaining);
            }
        }
        return new AllocationPlan(requested, allocations, unmet);
    }

    private static double distance(Map<String, Object> entry) {
        return Double.parseDouble(String.valueOf(entry.getOrDefault("distance_m", "0")));
    }

    private int count(Map<String, Object> entry) {
        Object value = entry.get(stockKey);
        if (value == null) {
            return 0;
        }
        try {
            return Integer.parseInt(String.valueOf(value));
        } catch (NumberFormatException ex) {
            throw new IllegalArgumentException(
                    stockKey + " of " + entry.get(idKey) + " is not a whole number: " + value, ex);
        }
    }

    private String toJson(AllocationPlan plan) throws JsonProcessingException {
        List<Map<String, Object>> rows = new ArrayList<>();
        for (Allocation a : plan.allocations()) {
            Map<String, Object> row = new HashMap<>();
            row.put("resource", a.resource());
            row.put(idKey, a.id());
            row.put(typeKey, a.type());
            row.put("allocated", a.amount());
            row.put("distance_m", a.distanceM());
            rows.add(row);
        }
        Map<String, Object> out = new HashMap<>();
        out.put("allocations", rows);
        out.put("unmet", plan.unmet());
        return M.writeValueAsString(out);
    }
}
