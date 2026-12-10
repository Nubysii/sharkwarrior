package com.sharkwarrior.registry;

import com.sharkwarrior.SharkWarriorMod;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModSounds {
    public static final DeferredRegister<SoundEvent> SOUNDS =
            DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, SharkWarriorMod.MOD_ID);

    private static final Map<String, RegistryObject<SoundEvent>> BY_NAME = new LinkedHashMap<>();

    public static final RegistryObject<SoundEvent> STEP = reg("step");
    public static final RegistryObject<SoundEvent> SWIM = reg("swim");
    public static final RegistryObject<SoundEvent> BREATH = reg("breath");
    public static final RegistryObject<SoundEvent> SWING = reg("swing");
    public static final RegistryObject<SoundEvent> HIT_AXE = reg("hit_axe");
    public static final RegistryObject<SoundEvent> CHARGE_UP = reg("charge_up");
    public static final RegistryObject<SoundEvent> SLAM = reg("slam");
    public static final RegistryObject<SoundEvent> SHOCKWAVE = reg("shockwave");
    public static final RegistryObject<SoundEvent> SWISH = reg("swish");
    public static final RegistryObject<SoundEvent> WHIP = reg("whip");
    public static final RegistryObject<SoundEvent> JAW_OPEN = reg("jaw_open");
    public static final RegistryObject<SoundEvent> BITE = reg("bite");
    public static final RegistryObject<SoundEvent> GUARD = reg("guard");
    public static final RegistryObject<SoundEvent> HURT = reg("hurt");
    public static final RegistryObject<SoundEvent> ROAR = reg("roar");
    public static final RegistryObject<SoundEvent> ROAR_LOUD = reg("roar_loud");
    public static final RegistryObject<SoundEvent> DEATH = reg("death");
    public static final RegistryObject<SoundEvent> AMBIENT = reg("ambient");

    private static RegistryObject<SoundEvent> reg(String name) {
        RegistryObject<SoundEvent> obj = SOUNDS.register(name,
                () -> SoundEvent.createVariableRangeEvent(new ResourceLocation(SharkWarriorMod.MOD_ID, name)));
        BY_NAME.put(name, obj);
        return obj;
    }

    /** Resolve o nome usado nas keyframes da animacao ("sharkwarrior.step" ou "step"). */
    public static SoundEvent byName(String id) {
        if (id == null) return null;
        String key = id.startsWith(SharkWarriorMod.MOD_ID + ".") ? id.substring(SharkWarriorMod.MOD_ID.length() + 1) : id;
        RegistryObject<SoundEvent> obj = BY_NAME.get(key);
        return obj == null ? null : obj.get();
    }
}
