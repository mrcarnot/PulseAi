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

    /**
     * Requires: the arguments satisfy the rep invariant.
     * 
     * @param resource the forecast resource covered
     * @param id stock entry id
     * @param type stock entry type
     * @param amount units sent
     * @param available units the entry holds
     * @param distanceM distance in metres
     * @throws IllegalArgumentException if the rep invariant would be broken
     */
    public Allocation(String resource, Object id, Object type, int amount, int available, double distanceM) {
        this.resource = resource;
        this.id = id;
        this.type = type;
        this.amount = amount;
        this.available = available;
        this.distanceM = distanceM;
        checkRep();
    }

    /** For {@code assert}: true if the rep invariant holds, otherwise {@link #checkRep} throws. */
    private boolean repOk() {
        checkRep();
        return true;
    }

    private void checkRep() {
        if (resource == null || amount <= 0 || amount > available || !(distanceM >= 0)) {
            throw new IllegalArgumentException("invalid allocation: " + resource + " from " + id
                    + ", amount " + amount + " of " + available + ", distance " + distanceM);
        }
    }

    /**
     * The forecast resource this covers.
     *
     * @return the forecast resource this covers
     */
    public String resource() {
        assert repOk();
        return resource;
    }

    /**
     * The id of the stock entry.
     *
     * @return the id of the stock entry
     */
    public Object id() {
        assert repOk();
        return id;
    }

    /**
     * The type of the stock entry.
     *
     * @return the type of the stock entry
     */
    public Object type() {
        assert repOk();
        return type;
    }

    /**
     * The number of units sent.
     *
     * @return the number of units sent
     */
    public int amount() {
        assert repOk();
        return amount;
    }

    /**
     * The distance to the entry in metres.
     *
     * @return the distance to the entry in metres
     */
    public double distanceM() {
        assert repOk();
        return distanceM;
    }
}
