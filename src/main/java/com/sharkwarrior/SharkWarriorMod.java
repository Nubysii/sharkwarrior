package com.sharkwarrior;

import com.sharkwarrior.registry.ModEntities;
import com.sharkwarrior.registry.ModItems;
import com.sharkwarrior.registry.ModSounds;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

@Mod(SharkWarriorMod.MOD_ID)
public class SharkWarriorMod {
    public static final String MOD_ID = "sharkwarrior";

    public SharkWarriorMod() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        ModEntities.ENTITIES.register(bus);
        ModSounds.SOUNDS.register(bus);
        ModItems.ITEMS.register(bus);
    }
}
