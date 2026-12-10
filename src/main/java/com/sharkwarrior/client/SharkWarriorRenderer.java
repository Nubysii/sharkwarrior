package com.sharkwarrior.client;

import com.sharkwarrior.entity.SharkWarriorEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;

public class SharkWarriorRenderer extends GeoEntityRenderer<SharkWarriorEntity> {
    public SharkWarriorRenderer(EntityRendererProvider.Context context) {
        super(context, new SharkWarriorModel());
        // textures/entity/shark_warrior_glowmask.png -> olhos de guardiao brilham no escuro
        addRenderLayer(new AutoGlowingGeoLayer<>(this));
        this.shadowRadius = 1.1F;
    }

    // A animacao "death" ja deita o corpo; evita a rotacao padrao de 90 graus do Minecraft.
    // (sem @Override de proposito: se a sua versao do GeckoLib nao tiver o metodo, ele e ignorado)
    protected float getDeathMaxRotation(SharkWarriorEntity animatable) {
        return 0.0F;
    }
}
