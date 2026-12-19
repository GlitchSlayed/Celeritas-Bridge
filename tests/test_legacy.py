"""JVM annotation fixture coverage; these are NOT publisher game binaries."""
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from celeritasbridge.classfile import ClassFile
from celeritasbridge.legacy import evaluate,pairs


class LegacyTest(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual(len(pairs("1.16.5-forge")["editions"]),2)
        self.assertEqual(len(pairs("1.18.2-forge")["editions"]),1)

    def test_subscription(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            def emit(name,data):
                file=root/(name+".java")
                file.write_text(data)
            emit("Mod", """
package net.minecraftforge.fml.common;
public @interface Mod {
    @java.lang.annotation.Retention(java.lang.annotation.RetentionPolicy.RUNTIME)
    @interface EventBusSubscriber {
        enum Bus { FORGE, MOD }
        Bus bus() default Bus.FORGE;
        String modid() default "";
        Class<?>[] value() default {};
    }
}""")
            emit("FMLClientSetupEvent","package net.minecraftforge.fml.event.lifecycle; public class FMLClientSetupEvent {}")
            emit("SubscribeEvent","package net.minecraftforge.eventbus.api; public @interface SubscribeEvent {}")
            cases = [
                ("LikelyMiss","@EventBusSubscriber(modid=\"embeddium\",value={String.class})","static","@SubscribeEvent","forge-bus-review"),
                ("Explicit","@EventBusSubscriber(bus=EventBusSubscriber.Bus.FORGE)","static","@SubscribeEvent","forge-bus-review"),
                ("Correct","@EventBusSubscriber(bus=EventBusSubscriber.Bus.MOD)","static","@SubscribeEvent","mod-bus-declared"),
                ("Manual","","static","@SubscribeEvent","manual-registration-review"),
                ("Instance","@EventBusSubscriber","","@SubscribeEvent","auto-subscriber-method-review"),
                ("Decoy","@EventBusSubscriber","static","",None),
            ]
            for name,tag,kind,ann,_ in cases:
                emit(name,"""
import net.minecraftforge.fml.common.Mod.EventBusSubscriber;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
"""+tag+" public class "+name+" { public static String fake = \"FORGE MOD flywheel\"; "
                     +ann+" public "+kind+" void setup(FMLClientSetupEvent e){} }")
            subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-proc:none","-d",d,
                            *root.glob("*.java")],check=True)
            for name,_,_,_,expected in cases:
                report=evaluate(ClassFile((root/(name+".class")).read_bytes()))
                self.assertEqual(report and report["state"],expected)
