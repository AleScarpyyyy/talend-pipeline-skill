package routines;

/**
 * Example validation routine.
 * One reject reason per record, in this order of precedence:
 * EMPTY_ARTICLE_CODE, INVALID_QUANTITY, INVALID_UNIT_PRICE, AMOUNT_OVERFLOW.
 * Compatible with Java 8 (Talend 8.0.1).
 */
public class JobValidation {

    public static String normalizeCode(String raw) {
        return raw == null ? "" : raw.trim().toUpperCase(java.util.Locale.ROOT);
    }

    /** 64-bit integer from a string; null if empty, not numeric or out of range. */
    public static Long parseLong(String raw) {
        if (raw == null) return null;
        String s = raw.trim();
        if (!s.matches("[+-]?[0-9]+")) return null;
        try { return Long.valueOf(s); } catch (NumberFormatException e) { return null; }
    }

    /** null if the record is valid, otherwise the reject reason. */
    public static String rejectReason(String code, String qty, String price) {
        if (normalizeCode(code).isEmpty()) return "EMPTY_ARTICLE_CODE";
        Long q = parseLong(qty);
        if (q == null || q <= 0) return "INVALID_QUANTITY";
        Long p = parseLong(price);
        if (p == null || p < 0) return "INVALID_UNIT_PRICE";
        try { Math.multiplyExact(q, p); } catch (ArithmeticException e) { return "AMOUNT_OVERFLOW"; }
        return null;
    }

    /** Call only if rejectReason(...) == null. */
    public static long amountCents(String qty, String price) {
        return Math.multiplyExact(parseLong(qty), parseLong(price));
    }
}
