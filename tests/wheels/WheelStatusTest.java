package dev.glitchslayed.celeritasbridge.wheels;

public final class WheelStatusTest {
    public static void main(String[] args) {
        verify("flywheel-not-detected",false,false,true,false,false);
        verify("flywheel-off",true,false,true,false,false);
        verify("shaders-off",true,true,false,false,false);
        verify("native-indirect",true,true,true,false,true);
        verify("native-instancing",true,true,true,true,false);
        verify("shaders-on-no-native-backend",true,true,true,false,false);
        System.out.println("Six diagnostic states passed (no graphics API initialization)");
    }
    static void verify(String expected, boolean detected, boolean on, boolean shaders,
                       boolean instanced, boolean indirect) {
        if (!expected.equals(WheelStatus.classify(detected,on,shaders,instanced,indirect)))
            throw new AssertionError(expected);
    }
}
