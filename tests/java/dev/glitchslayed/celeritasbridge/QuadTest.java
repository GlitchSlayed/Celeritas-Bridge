package dev.glitchslayed.celeritasbridge;

import dev.glitchslayed.celeritasbridge.coo.QuadBridge;

public final class QuadTest {
    public static void main(String[] args) {
        int n = 0;
        for (int b0 = 0; b0 < 16; b0++) for (int b1 = 0; b1 < 16; b1++)
            for (int s0 = 0; s0 < 16; s0++) for (int s1 = 0; s1 < 16; s1++) {
                int baked = (b0 << 4) | (s0 << 20);
                int sampled = (b1 << 4) | (s1 << 20);
                int expected = (Math.max(b0, b1) << 4) | (Math.max(s0, s1) << 20);
                if (QuadBridge.mergeBakedLight(baked, sampled) != expected)
                    throw new AssertionError("Incorrect block/sky merge");
                n++;
            }
        System.out.println(n + " light merges through the real renderer helper");
    }
}
