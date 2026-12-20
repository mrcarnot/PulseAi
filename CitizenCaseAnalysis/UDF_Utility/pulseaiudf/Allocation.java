package com.pulseaiudf;

/**
 * Immutable ADT: some units of one stock entry, sent for one resource.
 *
 * <p>Abstraction function: (resource, id, type, amount, available, distanceM) represents "send {@code amount}
 * of the {@code available} units held by entry {@code id}, {@code distanceM} metres away, to cover
 * {@code resource}".
 *
 * <p>Rep invariant: resource is not null; 0 &lt; amount &lt;= available; distanceM &gt;= 0.
 */
public final class Allocation {
    private final String resource;
    private final Object id;
    private final Object type;
    private final int amount;
    private final int available;
    private final double distanceM;

    public Allocation(String resource, Object id, Object type, int amount, int available, double distanceM) {
        this.resource = resource;
        this.id = id;
        this.type = type;
        this.amount = amount;
        this.available = available;
        this.distanceM = distanceM;
        checkRep();
    }

    private void checkRep() {
        if (resource == null || amount <= 0 || amount > available || !(distanceM >= 0)) {
            throw new IllegalArgumentException("invalid allocation: " + resource + " from " + id
                    + ", amount " + amount + " of " + available + ", distance " + distanceM);
        }
    }

    public String resource() {
        return resource;
    }

    public Object id() {
        return id;
    }

    public Object type() {
        return type;
    }

    public int amount() {
        return amount;
    }

    public double distanceM() {
        return distanceM;
    }
}
