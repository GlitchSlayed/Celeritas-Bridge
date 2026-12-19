package dev.glitchslayed.celeritasbridge.coo;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import org.embeddedt.embeddium.impl.util.ModelQuadUtil;

/** ABI for CoO's Forge 1.20.1 FWA fast-quad emitter, not an alias for Sodium. */
public final class QuadBridge {
    private QuadBridge() {}

    public static int mixARGBColors(int first, int second) {
        return ModelQuadUtil.mixARGBColors(first, second);
    }

    public static int mergeBakedLight(int baked, int sampled) {
        // The old two-argument path has no additional block-emission component.
        return ModelQuadUtil.mergeBakedLight(baked, 0, sampled);
    }

    /** Celeritas shares its quad interface across platforms, so the return is Object.
     * Use a checked cast to the actual MC type through a single cached public handle.
     */
    private static final class Sprite {
        static final MethodHandle MARK = bind();
        static MethodHandle bind() {
            try {
                ClassLoader loader = QuadBridge.class.getClassLoader();
                Class<?> sprite = Class.forName("net.minecraft.client.renderer.texture.TextureAtlasSprite", false, loader);
                Class<?> util = Class.forName("org.embeddedt.embeddium.api.render.texture.SpriteUtil", false, loader);
                return MethodHandles.publicLookup()
                    .findStatic(util, "markSpriteActive", MethodType.methodType(void.class, sprite))
                    .asType(MethodType.methodType(void.class, Object.class));
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("Celeritas sprite ABI changed; rebuild the profile", e);
            }
        }
    }

    public static void markSpriteActive(Object sprite) {
        try { Sprite.MARK.invokeExact(sprite); }
        catch (RuntimeException | Error e) { throw e; }
        catch (Throwable e) { throw new IllegalStateException("Could not activate sprite", e); }
    }
}
