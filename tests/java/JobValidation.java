package routines;

/**
 * Routine per POC_GENERAZIONE_JOB_CSV v0.1.
 * Un solo motivo di scarto per record, con precedenza:
 * EMPTY_ARTICLE_CODE, INVALID_QUANTITY, INVALID_UNIT_PRICE, AMOUNT_OVERFLOW.
 * Compatibile Java 8 (Talend 8.0.1).
 */
public class JobValidation {

    public static String normalizeCode(String raw) {
        return raw == null ? "" : raw.trim().toUpperCase(java.util.Locale.ROOT);
    }

    /** Intero a 64 bit da stringa; null se vuota, non numerica o fuori intervallo. */
    public static Long parseLong(String raw) {
        if (raw == null) return null;
        String s = raw.trim();
        if (!s.matches("[+-]?[0-9]+")) return null;
        try { return Long.valueOf(s); } catch (NumberFormatException e) { return null; }
    }

    /** null se il record e' valido, altrimenti il motivo di scarto. */
    public static String rejectReason(String code, String qty, String price) {
        if (normalizeCode(code).isEmpty()) return "EMPTY_ARTICLE_CODE";
        Long q = parseLong(qty);
        if (q == null || q <= 0) return "INVALID_QUANTITY";
        Long p = parseLong(price);
        if (p == null || p < 0) return "INVALID_UNIT_PRICE";
        try { Math.multiplyExact(q, p); } catch (ArithmeticException e) { return "AMOUNT_OVERFLOW"; }
        return null;
    }

    /** Da chiamare solo se rejectReason(...) == null. */
    public static long amountCents(String qty, String price) {
        return Math.multiplyExact(parseLong(qty), parseLong(price));
    }
}
