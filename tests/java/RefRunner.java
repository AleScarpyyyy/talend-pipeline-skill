import routines.JobValidation;
import java.nio.file.*; import java.util.*;

/** Runnable reference of the logic: same behaviour expected from the Job. */
public class RefRunner {
    public static void main(String[] a) throws Exception {
        List<String> in = Files.readAllLines(Paths.get(a[0]), java.nio.charset.StandardCharsets.UTF_8);
        List<String> ok = new ArrayList<>(), ko = new ArrayList<>();
        ok.add("article_code;quantity;unit_price_cents;amount_cents");
        ko.add("article_code_raw;quantity_raw;unit_price_cents_raw;reject_reason");
        for (String l : in.subList(1, in.size())) {
            String[] f = l.split(";", -1);
            String c = f[0], q = f.length > 1 ? f[1] : "", p = f.length > 2 ? f[2] : "";
            String r = JobValidation.rejectReason(c, q, p);
            if (r == null) ok.add(JobValidation.normalizeCode(c) + ";" + JobValidation.parseLong(q) + ";" + JobValidation.parseLong(p) + ";" + JobValidation.amountCents(q, p));
            else ko.add(c + ";" + q + ";" + p + ";" + r);
        }
        Files.write(Paths.get(a[1]), ok); Files.write(Paths.get(a[2]), ko);
    }
}
