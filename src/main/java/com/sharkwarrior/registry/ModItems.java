package com.sharkwarrior.registry;

import com.sharkwarrior.SharkWarriorMod;
import net.minecraft.world.item.Item;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModItems {
    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(ForgeRegistries.ITEMS, SharkWarriorMod.MOD_ID);

    public static final RegistryObject<Item> SHARK_WARRIOR_SPAWN_EGG = ITEMS.register("shark_warrior_spawn_egg",
            () -> new ForgeSpawnEggItem(ModEntities.SHARK_WARRIOR, 0x6E7880, 0x2A58C8, new Item.Properties()));
}
