package dev.glitchslayed.celeritasbridge;

import java.io.IOException;
import java.io.InputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Properties;

/**
 * A runtime consistency check, not a dependency resolver. The offline stage is
 * responsible for checking the exact input archives before Mixin can load.
 */
public final class Guard {
    private Guard() {}
    public static final String ID = "celeritasbridge";
    private static boolean started;

    public static synchronized void verify() {
        if (started) return;
        ClassLoader loader = Guard.class.getClassLoader();
        try (InputStream file = loader.getResourceAsStream("celeritasbridge.lock")) {
            if (file == null) throw new IOException("Missing celeritasbridge.lock");
            Properties lock = new Properties();
            lock.load(file);
            check(lock, loader);
            System.out.println("[Celeritas Bridge] " + lock.getProperty("target") + " / "
                + lock.getProperty("commit").substring(0, 10) + " / " + lock.getProperty("profiles"));
            started = true;
        } catch (IOException ex) {
            throw new IllegalStateException("Celeritas Bridge: stale or incomplete client profile. "
                + "Restore originals and rebuild against the selected Celeritas checkout.", ex);
        }
    }

    public static void registerOptional(String marker, String adapter) {
        if (Guard.class.getClassLoader().getResource(ID + "." + marker) == null) return;
        try {
            Class.forName("dev.glitchslayed.celeritasbridge." + adapter).getMethod("register").invoke(null);
        } catch (ReflectiveOperationException ex) {
            throw new IllegalStateException("Incomplete Celeritas Bridge profile: " + marker, ex);
        }
    }

    static void check(Properties lock, ClassLoader loader) throws IOException {
        if (!lock.getProperty("commit", "").matches("[0-9a-f]{40}") ||
                !lock.getProperty("renderer", "").matches("[0-9a-f]{64}") ||
                !lock.getProperty("target", "").matches("1\\.[0-9]+\\.[0-9]+-(forge|neoforge|fabric)"))
            throw new IOException("Malformed renderer lock");
        int count = 0;
        for (String key : lock.stringPropertyNames()) {
            if (!key.startsWith("class.")) continue;
            String path = key.substring(6).replace('.', '/') + ".class";
            try (InputStream input = loader.getResourceAsStream(path)) {
                if (input == null || !digest(input).equals(lock.getProperty(key)))
                    throw new IOException("Renderer or adapter class does not match: " + path);
            }
            count++;
        }
        if (count == 0) throw new IOException("No renderer witnesses");
    }

    static String digest(InputStream data) throws IOException {
        final MessageDigest d;
        try { d = MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException e) { throw new AssertionError(e); }
        byte[] buf = new byte[8192];
        for (int n; (n = data.read(buf)) != -1; ) d.update(buf, 0, n);
        StringBuilder out = new StringBuilder(64);
        for (byte b : d.digest()) {
            out.append(Character.forDigit((b >>> 4) & 15, 16));
            out.append(Character.forDigit(b & 15, 16));
        }
        return out.toString();
    }
}
