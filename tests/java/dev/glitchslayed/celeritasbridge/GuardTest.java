package dev.glitchslayed.celeritasbridge;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

public final class GuardTest {
    static void expectFailure(Properties p) {
        try { Guard.check(p, Guard.class.getClassLoader()); }
        catch (IOException expected) { return; }
        throw new AssertionError("invalid witness accepted");
    }

    public static void main(String[] args) throws Exception {
        Properties p = new Properties();
        p.setProperty("commit", "0123456789012345678901234567890123456789");
        p.setProperty("renderer", "0123456789012345678901234567890123456789012345678901234567890123");
        p.setProperty("target","1.20.1-forge");
        expectFailure(p);
        String key = "class.dev.glitchslayed.celeritasbridge.Guard";
        try (InputStream data = Guard.class.getResourceAsStream("Guard.class")) {
            p.setProperty(key, Guard.digest(data));
        }
        Guard.check(p, Guard.class.getClassLoader());
        p.setProperty(key, "wrong");
        expectFailure(p);
        p.remove(key);
        p.setProperty("class.nonexistent.Missing", "wrong");
        expectFailure(p);
        System.out.println("Guard positive + 3 refusals");
    }
}
