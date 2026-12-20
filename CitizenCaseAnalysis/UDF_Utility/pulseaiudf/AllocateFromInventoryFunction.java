package com.pulseaiudf;

import java.util.Map;
import org.apache.flink.table.functions.ScalarFunction;

/** Flink function: allocate supplies. Contract: docs/specs/allocation-udfs.md. */
public class AllocateFromInventoryFunction extends ScalarFunction {
    private static final long serialVersionUID = 1L;

    private static final Allocator ALLOCATOR = new Allocator(
            Map.of("water_bottles", "water_bottle", "blankets", "blanket"),
            "item_id", "item_type", "available_qty");

    /**
     * Allocate supplies to a forecast, nearest first.
     * 
     * <p>Requires: both arguments are JSON; forecast numbers are 0 or more.
     * Effects: returns the allocations made and the amounts that could not be covered.
     * 
     * @param inventoryJson JSON list of stock entries
     * @param forecastJson JSON object of resource to number needed
     * @return JSON object with "allocations" and "unmet"
     * @throws IllegalArgumentException if a forecast number or a stock count is invalid
     * @throws Exception if an argument is not valid JSON
     */
    public String eval(String inventoryJson, String forecastJson) throws Exception {
        return ALLOCATOR.allocate(inventoryJson, forecastJson);
    }
}
