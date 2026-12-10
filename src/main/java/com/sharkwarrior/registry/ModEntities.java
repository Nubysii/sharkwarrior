package com.sharkwarrior.registry;

import com.sharkwarrior.SharkWarriorMod;
import com.sharkwarrior.entity.SharkWarriorEntity;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModEntities {
    public static final DeferredRegister<EntityType<?>> ENTITIES =
            DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, SharkWarriorMod.MOD_ID);

    public static final RegistryObject<EntityType<SharkWarriorEntity>> SHARK_WARRIOR = ENTITIES.register("shark_warrior",
            () -> EntityType.Builder.of(SharkWarriorEntity::new, MobCategory.MONSTER)
                    .sized(1.2F, 2.7F)
                    .clientTrackingRange(10)
                    .build(new ResourceLocation(SharkWarriorMod.MOD_ID, "shark_warrior").toString()));
}
