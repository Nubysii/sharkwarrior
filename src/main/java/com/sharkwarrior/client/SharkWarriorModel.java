package com.sharkwarrior.client;

import com.sharkwarrior.SharkWarriorMod;
import com.sharkwarrior.entity.SharkWarriorEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

public class SharkWarriorModel extends GeoModel<SharkWarriorEntity> {
    private static final ResourceLocation MODEL = new ResourceLocation(SharkWarriorMod.MOD_ID, "geo/entity/shark_warrior.geo.json");
    private static final ResourceLocation TEXTURE = new ResourceLocation(SharkWarriorMod.MOD_ID, "textures/entity/shark_warrior.png");
    private static final ResourceLocation ANIMATION = new ResourceLocation(SharkWarriorMod.MOD_ID, "animations/entity/shark_warrior.animation.json");

    @Override
    public ResourceLocation getModelResource(SharkWarriorEntity animatable) {
        return MODEL;
    }

    @Override
    public ResourceLocation getTextureResource(SharkWarriorEntity animatable) {
        return TEXTURE;
    }

    @Override
    public ResourceLocation getAnimationResource(SharkWarriorEntity animatable) {
        return ANIMATION;
    }
}
