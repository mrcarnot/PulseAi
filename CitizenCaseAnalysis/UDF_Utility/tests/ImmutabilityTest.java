import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.pulseaiudf.AllocateFromAssetsFunction;
import com.pulseaiudf.AllocateFromInventoryFunction;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import org.junit.jupiter.api.Test;

class ImmutabilityTest {
    @Test
    void staticFieldsAreFinal() {
        for (Class<?> type : new Class<?>[] {AllocateFromAssetsFunction.class, AllocateFromInventoryFunction.class}) {
            for (Field field : type.getDeclaredFields()) {
                if (Modifier.isStatic(field.getModifiers())) {
                    assertTrue(Modifier.isFinal(field.getModifiers()), type.getSimpleName() + "." + field.getName());
                }
            }
        }
    }

    @Test
    void oneCallDoesNotAffectTheNext() throws Exception {
        AllocateFromAssetsFunction udf = new AllocateFromAssetsFunction();
        String stock = "[{\"asset_id\":\"A\",\"asset_type\":\"ambulance\",\"available_count\":2,\"distance_m\":5}]";
        String first = udf.eval(stock, "{\"ambulances\":2}");
        assertEquals(first, udf.eval(stock, "{\"ambulances\":2}"));
    }
}
