import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import com.pulseaiudf.AllocateFromAssetsFunction;
import com.pulseaiudf.Allocation;
import com.pulseaiudf.AllocationPlan;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

/** The rep invariants, at their boundaries. */
class AllocationPlanTest {
    private static Allocation allocation(int amount, int available, double distance) {
        return new Allocation("beds", "B", "hospital_bed", amount, available, distance);
    }

    @Test
    void amountMustBeFromOneUpToWhatIsAvailable() {
        assertDoesNotThrow(() -> allocation(1, 1, 0));
        assertThrows(IllegalArgumentException.class, () -> allocation(0, 5, 0));
        assertThrows(IllegalArgumentException.class, () -> allocation(6, 5, 0));
        assertThrows(IllegalArgumentException.class, () -> allocation(1, 1, -1));
    }

    @Test
    void allocatedPlusUnmetMustEqualRequested() {
        List<Allocation> two = List.of(allocation(2, 2, 0));
        assertDoesNotThrow(() -> new AllocationPlan(Map.of("beds", 3), two, Map.of("beds", 1)));
        assertThrows(IllegalArgumentException.class,
                () -> new AllocationPlan(Map.of("beds", 3), two, Map.of()));
        assertThrows(IllegalArgumentException.class,
                () -> new AllocationPlan(Map.of(), two, Map.of()));
        assertThrows(IllegalArgumentException.class,
                () -> new AllocationPlan(Map.of("beds", 2), two, Map.of("beds", 0)));
    }

    @Test
    void theRepIsNotExposed() {
        List<Allocation> source = new ArrayList<>(List.of(allocation(1, 1, 0)));
        AllocationPlan plan = new AllocationPlan(Map.of("beds", 1), source, Map.of());
        source.clear();
        assertEquals(1, plan.allocations().size());
        assertThrows(UnsupportedOperationException.class, () -> plan.allocations().clear());
        assertThrows(UnsupportedOperationException.class, () -> plan.unmet().put("beds", 9));
    }

    @Test
    void negativeForecastIsRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> new AllocateFromAssetsFunction().eval("[]", "{\"beds\":-1}"));
    }
}
