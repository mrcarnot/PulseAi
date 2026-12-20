package com.pulseaiudf;

import java.util.Map;
import org.apache.flink.table.functions.ScalarFunction;

/** Flink function: allocate vehicles, staff and beds. Contract: docs/specs/allocation-udfs.md. */
public class AllocateFromAssetsFunction extends ScalarFunction {
    private static final long serialVersionUID = 1L;

    private static final Allocator ALLOCATOR = new Allocator(
            Map.of(
                    "ambulances", "ambulance",
                    "fire_trucks", "fire_truck",
                    "doctors", "doctor",
                    "nurses", "nurse",
                    "beds", "hospital_bed"),
            "asset_id", "asset_type", "available_count");

    /**
     * Allocate vehicles, staff and beds to a forecast, nearest first.
     * 
     * <p>Requires: both arguments are JSON; forecast numbers are 0 or more.
     * Effects: returns the allocations made and the amounts that could not be covered.
     * 
     * @param availableAssetsJson JSON list of stock entries
     * @param forecastJson JSON object of resource to number needed
     * @return JSON object with "allocations" and "unmet"
     * @throws IllegalArgumentException if a forecast number or a stock count is invalid
     * @throws Exception if an argument is not valid JSON
     */
    public String eval(String availableAssetsJson, String forecastJson) throws Exception {
        return ALLOCATOR.allocate(availableAssetsJson, forecastJson);
    }
}
