package com.pulseaiudf;

import java.util.Map;
import org.apache.flink.table.functions.ScalarFunction;

/** Flink function: allocate supplies. Contract: docs/specs/allocation-udfs.md. */
public class AllocateFromInventoryFunction extends ScalarFunction {
    private static final long serialVersionUID = 1L;

    private static final Allocator ALLOCATOR = new Allocator(
            Map.of("water_bottles", "water_bottle", "blankets", "blanket"),
            "item_id", "item_type", "available_qty");

    public String eval(String inventoryJson, String forecastJson) throws Exception {
        return ALLOCATOR.allocate(inventoryJson, forecastJson);
    }
}
