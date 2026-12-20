package com.pulseaiudf;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Immutable ADT: what to send for a forecast, and what cannot be covered.
 *
 * <p>Abstraction function: (requested, allocations, unmet) represents a response plan in which each
 * {@link Allocation} is sent and {@code unmet.get(r)} units of resource r are still missing.
 *
 * <p>Rep invariant: every requested number is &gt;= 0; every allocation is for a requested resource;
 * unmet values are &gt; 0; for every requested resource r, the amounts allocated to r plus unmet(r)
 * equal requested(r). (Each allocation checks amount &lt;= available itself.)
 */
public final class AllocationPlan {
    private final Map<String, Integer> requested;
    private final List<Allocation> allocations;
    private final Map<String, Integer> unmet;

    /**
     * Copies the arguments, so later changes to them have no effect.
     * 
     * @param requested resource to number needed
     * @param allocations the units to send
     * @param unmet resource to number still missing
     * @throws IllegalArgumentException if the rep invariant would be broken
     */
    public AllocationPlan(Map<String, Integer> requested, List<Allocation> allocations, Map<String, Integer> unmet) {
        // copies, so that later changes to the arguments cannot break the invariant
        this.requested = Collections.unmodifiableMap(new HashMap<>(requested));
        this.allocations = Collections.unmodifiableList(new ArrayList<>(allocations));
        this.unmet = Collections.unmodifiableMap(new HashMap<>(unmet));
        checkRep();
    }

    /** For {@code assert}: true if the rep invariant holds, otherwise {@link #checkRep} throws. */
    private boolean repOk() {
        checkRep();
        return true;
    }

    private void checkRep() {
        Map<String, Integer> covered = new HashMap<>();
        for (Allocation a : allocations) {
            check(requested.containsKey(a.resource()), "allocation for a resource nobody asked for: " + a.resource());
            covered.merge(a.resource(), a.amount(), Integer::sum);
        }
        for (Map.Entry<String, Integer> e : unmet.entrySet()) {
            check(requested.containsKey(e.getKey()) && e.getValue() > 0, "bad unmet entry: " + e);
        }
        for (Map.Entry<String, Integer> e : requested.entrySet()) {
            int total = covered.getOrDefault(e.getKey(), 0) + unmet.getOrDefault(e.getKey(), 0);
            check(e.getValue() >= 0 && total == e.getValue(), "amounts do not add up for " + e.getKey());
        }
    }

    private static void check(boolean condition, String message) {
        if (!condition) {
            throw new IllegalArgumentException(message);
        }
    }

    /**
     * The allocations, as an unmodifiable list.
     *
     * @return the allocations, as an unmodifiable list
     */
    public List<Allocation> allocations() {
        assert repOk();
        return allocations;
    }

    /**
     * The missing amounts, as an unmodifiable map.
     *
     * @return the missing amounts, as an unmodifiable map
     */
    public Map<String, Integer> unmet() {
        assert repOk();
        return unmet;
    }
}
