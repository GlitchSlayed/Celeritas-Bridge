package dev.glitchslayed.celeritasbridge.renderhooks.fpscap;

import com.rique.sodiumfpscapfix.FpsCapConstants;
import com.rique.sodiumfpscapfix.FpsCapSupport;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import org.embeddedt.embeddium.impl.gui.framework.DrawContext;
import org.embeddedt.embeddium.impl.gui.framework.InteractionContext;
import org.embeddedt.embeddium.impl.util.Dim2i;
import org.taumc.celeritas.api.options.control.Control;
import org.taumc.celeritas.api.options.control.ControlElement;
import org.taumc.celeritas.api.options.structure.Option;

final class CapControl implements Control<Integer> {
    private final Option<Integer> option;
    CapControl(Option<Integer> option) { this.option = option; }
    @Override public Option<Integer> getOption() { return option; }
    @Override public int getMaxWidth() { return 105; }
    @Override public ControlElement<Integer> createElement(Dim2i dim) { return new Row(option,dim); }

    private static class Row extends ControlElement<Integer> {
        Row(Option<Integer> option, Dim2i dim) { super(option,dim); }
        private Dim2i editBounds() {
            int width = Math.min(94, Math.max(32, dim.width()/2));
            return new Dim2i(dim.getLimitX()-width-3,dim.y()+2,width,dim.height()-4);
        }

        @Override public void render(DrawContext ctx,int x,int y,float dt) {
            super.render(ctx,x,y,dt);
            Dim2i b = editBounds();
            int cap = option.getValue();
            String value = cap+" FPS";
            ctx.fill(b.x(),b.y(),b.getLimitX(),b.getLimitY(),0xFF252525);
            ctx.drawString(value,b.x()+6,b.getCenterY()-4,option.isAvailable()?0xFFFFFFFF:0xFF9A9A9A);
        }

        @Override public boolean mouseClicked(InteractionContext ctx,double x,double y,int button) {
            if (button!=0 || !option.isAvailable() || !editBounds().containsCursor(x,y)) return false;
            Minecraft mc = Minecraft.getInstance();
            Screen parent = mc.screen;
            if (parent==null) return false;
            ctx.playClickSound();
            mc.setScreen(new Editor(parent,option));
            return true;
        }
    }

    private static final class Editor extends Screen {
        private final Screen parent;
        private final Option<Integer> option;
        private EditBox number;
        private String pendingText;

        Editor(Screen parent,Option<Integer> option) {
            super(Component.translatable("options.framerateLimit"));
            this.parent=parent;
            this.option=option;
            int initial=option.getValue();
            this.pendingText=Integer.toString(Math.min(initial,FpsCapConstants.MAX_FPS_CAP));
        }

        @Override protected void init() {
            int x = width/2, y = height/2;
            number = new EditBox(font,x-73,y-28,146,20,getTitle());
            number.setMaxLength(7);
            number.setFilter(s -> s.isEmpty() || s.chars().allMatch(FpsCapSupport::isAsciiDigit));
            number.setValue(pendingText);
            Button done = Button.builder(Component.translatable("gui.done"), b -> {
                if (!number.getValue().isEmpty()) stageCap(FpsCapSupport.parseAndClamp(number.getValue()));
            }).bounds(x-75,y+7,71,20).build();
            done.active = !pendingText.isEmpty();
            number.setResponder(s -> { pendingText=s; done.active=!s.isEmpty(); });
            addRenderableWidget(number);
            addRenderableWidget(done);
            addRenderableWidget(Button.builder(Component.translatable("gui.cancel"), b -> onClose())
                    .bounds(x+4,y+7,71,20).build());
            setInitialFocus(number);
        }

        private void stageCap(int value) {
            option.setValue(value); // apply/undo still belong to Celeritas.
            onClose();
        }

        @Override public void onClose() {
            if (minecraft!=null) minecraft.setScreen(parent);
        }

        @Override public void render(GuiGraphics graphics,int x,int y,float dt) {
            renderBackground(graphics,x,y,dt);
            super.render(graphics,x,y,dt);
            graphics.drawCenteredString(font,getTitle(),width/2,height/2-48,0xFFFFFFFF);
        }
    }
}
