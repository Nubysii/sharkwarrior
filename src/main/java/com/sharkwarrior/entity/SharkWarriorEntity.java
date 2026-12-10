package com.sharkwarrior.entity;

import com.sharkwarrior.registry.ModSounds;
import java.util.EnumSet;
import java.util.List;
import java.util.UUID;
import java.util.function.Consumer;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.MoveControl;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.RandomSwimmingGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.navigation.GroundPathNavigation;
import net.minecraft.world.entity.ai.navigation.WaterBoundPathNavigation;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.animal.IronGolem;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.Animation;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.AnimationState;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.keyframe.event.ParticleKeyframeEvent;
import software.bernie.geckolib.core.keyframe.event.SoundKeyframeEvent;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Guerreiro Tubarao de Coral.
 * Mob anfibio com machado de prismarinho. Animacoes via GeckoLib; o dano/hitbox de cada golpe e aplicado
 * no servidor nos "ticks de impacto" definidos em {@link Attack}, sincronizados com a animacao.
 */
public class SharkWarriorEntity extends Monster implements GeoEntity {

    // ------------------------------------------------------------------ ataques (moveset)
    public enum Attack {
        NONE("", 0, new int[]{}, 0, 0, 0, 0, 0f, false),
        // nome, duracao (ticks), ticks de impacto, alcance min, alcance max, peso, cooldown, mult. de dano, loop
        SLASH_H("slash_h", 22, new int[]{9}, 0, 4.6, 30, 24, 1.0f, false),
        SLASH_V("slash_v", 24, new int[]{10}, 0, 4.6, 26, 28, 1.1f, false),
        OVERHEAD("overhead", 36, new int[]{18}, 1.5, 5.5, 16, 70, 1.7f, false),
        SPIN("spin", 34, new int[]{11, 15, 19, 23}, 0, 5.0, 12, 110, 0.6f, false),
        THRUST("thrust", 25, new int[]{10}, 3.0, 8.0, 22, 60, 1.3f, false),
        TAIL_WHIP("tail_whip", 21, new int[]{10}, 0, 4.0, 10, 70, 0.9f, false),
        BITE("bite", 21, new int[]{8}, 0, 3.4, 18, 50, 1.25f, false),
        GROUND_SLAM("ground_slam", 40, new int[]{19}, 0, 9.0, 8, 220, 1.4f, false),
        CHARGE("charge", 26, new int[]{}, 6.0, 20.0, 14, 160, 1.2f, true),
        GUARD("guard", 18, new int[]{}, 0, 0, 0, 0, 0f, false),
        ROAR("roar", 46, new int[]{14}, 0, 0, 0, 0, 0.3f, false);

        public final String anim;
        public final int length;
        public final int[] impacts;
        public final double minRange, maxRange;
        public final int weight, cooldown;
        public final float damageMul;
        public final RawAnimation raw;

        Attack(String anim, int length, int[] impacts, double min, double max, int weight, int cooldown, float mul, boolean loop) {
            this.anim = anim;
            this.length = length;
            this.impacts = impacts;
            this.minRange = min;
            this.maxRange = max;
            this.weight = weight;
            this.cooldown = cooldown;
            this.damageMul = mul;
            String full = "animation.shark_warrior." + anim;
            this.raw = anim.isEmpty() ? null : (loop ? RawAnimation.begin().thenLoop(full)
                    : RawAnimation.begin().then(full, Animation.LoopType.PLAY_ONCE));
        }

        public static Attack byId(int id) {
            Attack[] all = values();
            return id < 0 || id >= all.length ? NONE : all[id];
        }
    }

    private static final EntityDataAccessor<Integer> ATTACK = SynchedEntityData.defineId(SharkWarriorEntity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Boolean> ENRAGED = SynchedEntityData.defineId(SharkWarriorEntity.class, EntityDataSerializers.BOOLEAN);

    private static final UUID ENRAGE_SPEED_ID = UUID.fromString("5b1e0c1a-3f60-4f0e-9f1a-0a1d7a7c0a01");
    private static final UUID ENRAGE_DAMAGE_ID = UUID.fromString("5b1e0c1a-3f60-4f0e-9f1a-0a1d7a7c0a02");

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private final WaterBoundPathNavigation waterNavigation;
    private final GroundPathNavigation groundNavigation;

    private final int[] cooldowns = new int[Attack.values().length];
    private int attackTick;
    private int globalCooldown = 40;
    private boolean pendingEnrageRoar;
    private boolean chargeHit;

    public SharkWarriorEntity(EntityType<? extends SharkWarriorEntity> type, Level level) {
        super(type, level);
        this.xpReward = 40;
        this.setMaxUpStep(1.1F);
        this.moveControl = new SharkMoveControl(this);
        this.setPathfindingMalus(BlockPathTypes.WATER, 0.0F);
        this.waterNavigation = new WaterBoundPathNavigation(this, level);
        this.groundNavigation = new GroundPathNavigation(this, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 160.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.27D)
                .add(Attributes.ATTACK_DAMAGE, 10.0D)
                .add(Attributes.FOLLOW_RANGE, 40.0D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.75D)
                .add(Attributes.ARMOR, 8.0D)
                .add(Attributes.ARMOR_TOUGHNESS, 2.0D);
    }

    public static boolean checkSpawnRules(EntityType<SharkWarriorEntity> type, ServerLevelAccessor level, MobSpawnType reason,
                                          BlockPos pos, RandomSource random) {
        if (level.getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL) return false;
        if (reason == MobSpawnType.SPAWNER) return true;
        return pos.getY() < level.getSeaLevel() - 8
                && level.getFluidState(pos).is(FluidTags.WATER)
                && random.nextInt(40) == 0;
    }

    // ------------------------------------------------------------------ dados
    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(ATTACK, Attack.NONE.ordinal());
        this.entityData.define(ENRAGED, false);
    }

    public Attack getAttack() {
        return Attack.byId(this.entityData.get(ATTACK));
    }

    public boolean isEnraged() {
        return this.entityData.get(ENRAGED);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("Enraged", isEnraged());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.getBoolean("Enraged")) applyEnrage();
    }

    @Nullable
    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty, MobSpawnType reason,
                                        @Nullable SpawnGroupData data, @Nullable CompoundTag tag) {
        SpawnGroupData result = super.finalizeSpawn(level, difficulty, reason, data, tag);
        startAttack(Attack.ROAR);               // rugido de apresentacao
        return result;
    }

    // ------------------------------------------------------------------ IA
    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(1, new SharkAttackGoal(this));
        this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.8D));
        this.goalSelector.addGoal(6, new RandomSwimmingGoal(this, 0.9D, 40));
        this.goalSelector.addGoal(7, new LookAtPlayerGoal(this, Player.class, 12.0F));
        this.goalSelector.addGoal(8, new RandomLookAroundGoal(this));
        this.targetSelector.addGoal(1, new HurtByTargetGoal(this, SharkWarriorEntity.class));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
        this.targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, IronGolem.class, true));
    }

    @Override
    public boolean canBreatheUnderwater() {
        return true;
    }

    @Override
    public boolean isPushedByFluid() {
        return !this.isSwimming();
    }

    @Override
    public void updateSwimming() {
        if (!this.level().isClientSide) {
            if (this.isEffectiveAi() && this.isInWater()) {
                this.navigation = this.waterNavigation;
                this.setSwimming(true);
            } else {
                this.navigation = this.groundNavigation;
                this.setSwimming(false);
            }
        }
    }

    @Override
    public void travel(Vec3 vec) {
        if (this.isEffectiveAi() && this.isInWater()) {
            this.moveRelative(0.01F, vec);
            this.move(MoverType.SELF, this.getDeltaMovement());
            this.setDeltaMovement(this.getDeltaMovement().scale(0.9D));
        } else {
            super.travel(vec);
        }
    }

    /** Movimento 3D na agua (mesma ideia do Afogado), terrestre fora dela. */
    static class SharkMoveControl extends MoveControl {
        private final SharkWarriorEntity shark;

        SharkMoveControl(SharkWarriorEntity shark) {
            super(shark);
            this.shark = shark;
        }

        @Override
        public void tick() {
            LivingEntity target = this.shark.getTarget();
            if (this.shark.isInWater()) {
                if (target != null && target.getY() > this.shark.getY()) {
                    this.shark.setDeltaMovement(this.shark.getDeltaMovement().add(0.0D, 0.002D, 0.0D));
                }
                if (this.operation != Operation.MOVE_TO || this.shark.getNavigation().isDone()) {
                    this.shark.setSpeed(0.0F);
                    return;
                }
                double dx = this.wantedX - this.shark.getX();
                double dy = this.wantedY - this.shark.getY();
                double dz = this.wantedZ - this.shark.getZ();
                double dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
                if (dist < 1.0E-4D) return;
                dy /= dist;
                float yaw = (float) (Mth.atan2(dz, dx) * (180.0D / Math.PI)) - 90.0F;
                this.shark.setYRot(this.rotlerp(this.shark.getYRot(), yaw, 90.0F));
                this.shark.yBodyRot = this.shark.getYRot();
                float speed = (float) (this.speedModifier * this.shark.getAttributeValue(Attributes.MOVEMENT_SPEED));
                float lerped = Mth.lerp(0.125F, this.shark.getSpeed(), speed);
                this.shark.setSpeed(lerped);
                this.shark.setDeltaMovement(this.shark.getDeltaMovement().add(
                        lerped * dx / dist * 0.005D, lerped * dy * 0.1D, lerped * dz / dist * 0.005D));
            } else {
                if (!this.shark.onGround()) {
                    this.shark.setDeltaMovement(this.shark.getDeltaMovement().add(0.0D, -0.008D, 0.0D));
                }
                super.tick();
            }
        }
    }

    /** Persegue o alvo e escolhe golpes do moveset conforme distancia, angulo e cooldowns. */
    static class SharkAttackGoal extends Goal {
        private final SharkWarriorEntity shark;
        private int repath;

        SharkAttackGoal(SharkWarriorEntity shark) {
            this.shark = shark;
            this.setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            LivingEntity t = shark.getTarget();
            return t != null && t.isAlive();
        }

        @Override
        public boolean canContinueToUse() {
            return canUse();
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void start() {
            shark.setAggressive(true);
            repath = 0;
        }

        @Override
        public void stop() {
            shark.setAggressive(false);
            shark.getNavigation().stop();
        }

        @Override
        public void tick() {
            LivingEntity target = shark.getTarget();
            if (target == null) return;
            if (shark.getAttack() != Attack.NONE) {
                if (shark.getAttack() != Attack.CHARGE) shark.getNavigation().stop();
                return;
            }
            shark.getLookControl().setLookAt(target, 30.0F, 30.0F);
            double dist = shark.distanceTo(target);
            if (--repath <= 0) {
                repath = 4 + shark.getRandom().nextInt(7);
                if (dist > 2.2D) shark.getNavigation().moveTo(target, 1.25D);
            }
            Attack pick = shark.pickAttack(target, dist);
            if (pick != null) shark.startAttack(pick);
        }
    }

    // ------------------------------------------------------------------ moveset
    @Nullable
    private Attack pickAttack(LivingEntity target, double dist) {
        if (globalCooldown > 0 || getAttack() != Attack.NONE) return null;
        boolean los = hasLineOfSight(target);
        Vec3 look = Vec3.directionFromRotation(0, getYRot());
        Vec3 to = target.position().subtract(position());
        double h = Math.sqrt(to.x * to.x + to.z * to.z);
        double facing = h < 0.01 ? 1 : (look.x * to.x + look.z * to.z) / h;     // 1 = alvo a frente, -1 = atras
        boolean behind = facing < -0.2;

        int total = 0;
        int[] w = new int[Attack.values().length];
        for (Attack a : Attack.values()) {
            if (a.weight <= 0 || cooldowns[a.ordinal()] > 0) continue;
            if (dist < a.minRange || dist > a.maxRange) continue;
            if (!los && a != Attack.GROUND_SLAM) continue;
            int weight = a.weight;
            if (a == Attack.TAIL_WHIP) weight = behind ? 80 : (dist < 3.0 ? weight : 0);
            else if (behind) weight = 0;                                   // so golpes de costas: cauda
            if (a == Attack.GROUND_SLAM && getHealth() > getMaxHealth() * 0.8F && !isEnraged()) weight = 0;
            if (a == Attack.SPIN && countVictimsNear(5.0) < 2 && random.nextInt(3) != 0) weight = 0;
            w[a.ordinal()] = weight;
            total += weight;
        }
        if (total <= 0) return null;
        int roll = random.nextInt(total);
        for (Attack a : Attack.values()) {
            roll -= w[a.ordinal()];
            if (roll < 0) return a;
        }
        return null;
    }

    private int countVictimsNear(double r) {
        return level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(r), this::isValidVictim).size();
    }

    public void startAttack(Attack a) {
        if (level().isClientSide) return;
        this.entityData.set(ATTACK, a.ordinal());
        this.attackTick = 0;
        this.chargeHit = false;
        if (a == Attack.ROAR && !isEnraged() && pendingEnrageRoar) applyEnrage();
        float scale = isEnraged() ? 0.7F : 1.0F;
        cooldowns[a.ordinal()] = (int) (a.cooldown * scale);
    }

    private void endAttack() {
        Attack a = getAttack();
        this.entityData.set(ATTACK, Attack.NONE.ordinal());
        this.attackTick = 0;
        this.globalCooldown = isEnraged() ? 6 : 14;
        if (a == Attack.ROAR) pendingEnrageRoar = false;
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        for (int i = 0; i < cooldowns.length; i++) if (cooldowns[i] > 0) cooldowns[i]--;
        if (globalCooldown > 0) globalCooldown--;

        if (pendingEnrageRoar && getAttack() == Attack.NONE && !isEnraged()) startAttack(Attack.ROAR);

        Attack a = getAttack();
        if (a == Attack.NONE) return;
        attackTick++;
        LivingEntity target = getTarget();

        // congela o deslocamento normal durante o golpe (exceto investidas)
        if (a != Attack.CHARGE) {
            getNavigation().stop();
            setSpeed(0);
        }
        // vira para o alvo ate pouco antes do impacto
        int firstImpact = a.impacts.length > 0 ? a.impacts[0] : 0;
        if (target != null && a != Attack.GUARD && a != Attack.ROAR && a != Attack.TAIL_WHIP && attackTick < Math.max(2, firstImpact - 3)) {
            faceTarget(target, 28.0F);
        }

        switch (a) {
            case OVERHEAD -> { if (attackTick == 13) lunge(0.35); }
            case THRUST -> { if (attackTick >= 7 && attackTick <= 10) lunge(0.5); }
            case SLASH_H, SLASH_V -> { if (attackTick == firstImpact - 3) lunge(0.25); }
            case CHARGE -> tickCharge(target);
            default -> { }
        }

        for (int i = 0; i < a.impacts.length; i++) {
            if (attackTick == a.impacts[i]) performImpact(a, i);
        }
        if (attackTick >= a.length) endAttack();
    }

    private void faceTarget(LivingEntity t, float maxStep) {
        double dx = t.getX() - getX();
        double dz = t.getZ() - getZ();
        float want = (float) (Mth.atan2(dz, dx) * (180.0D / Math.PI)) - 90.0F;
        float yaw = Mth.approachDegrees(getYRot(), want, maxStep);
        setYRot(yaw);
        yBodyRot = yaw;
        yHeadRot = yaw;
    }

    private void lunge(double power) {
        Vec3 dir = Vec3.directionFromRotation(0, getYRot()).scale(power);
        Vec3 d = getDeltaMovement();
        setDeltaMovement(d.x + dir.x, d.y, d.z + dir.z);
        hasImpulse = true;
    }

    private void tickCharge(@Nullable LivingEntity target) {
        if (target != null && attackTick < 18) faceTarget(target, 12.0F);
        double speed = isInWater() ? 0.55D : 0.8D;
        Vec3 dir = Vec3.directionFromRotation(0, getYRot());
        double vy = getDeltaMovement().y;
        if (isInWater() && target != null) {
            vy = Mth.clamp((target.getY() + target.getBbHeight() * 0.4 - getY()) * 0.12, -0.25, 0.25);
        }
        setDeltaMovement(dir.x * speed, vy, dir.z * speed);
        hasImpulse = true;
        if (attackTick % 3 == 0 && !chargeHit) {
            Vec3 c = position().add(dir.scale(1.6));
            if (hitCircle(c, 2.2, Attack.CHARGE.damageMul, 1.5, 0.35, e -> e.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 30, 1))) > 0) {
                chargeHit = true;
                cooldowns[Attack.SLASH_H.ordinal()] = 0;           // emenda com golpe de machado
                cooldowns[Attack.OVERHEAD.ordinal()] = 0;
                globalCooldown = 0;
                this.entityData.set(ATTACK, Attack.NONE.ordinal());
                attackTick = 0;
                setDeltaMovement(getDeltaMovement().scale(0.2));
            }
        }
    }

    private void performImpact(Attack a, int index) {
        Vec3 look = Vec3.directionFromRotation(0, getYRot());
        switch (a) {
            case SLASH_H -> hitCone(4.6, 150, a.damageMul, 0.9, 0.10, null);
            case SLASH_V -> hitCone(4.6, 120, a.damageMul, 0.7, 0.35, null);
            case OVERHEAD -> hitCircle(position().add(look.scale(3.0)), 3.4, a.damageMul, 1.0, 0.5,
                    e -> e.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 50, 2)));
            case SPIN -> hitCircle(position(), 5.0, a.damageMul, 0.8, 0.25, null);
            case THRUST -> hitLine(look, 7.0, 1.5, a.damageMul, 1.1, 0.15);
            case TAIL_WHIP -> hitCircle(position().subtract(look.scale(2.2)), 3.6, a.damageMul, 1.3, 0.2, null);
            case BITE -> {
                int hits = hitCone(3.6, 80, a.damageMul, 0.4, 0.0, e -> {
                    e.addEffect(new MobEffectInstance(MobEffects.POISON, 60, 0));
                    heal(2.0F);
                });
                if (hits > 0) heal(4.0F);
            }
            case GROUND_SLAM -> hitCircle(position(), 7.0, a.damageMul, 1.2, 0.7,
                    e -> e.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1)));
            case ROAR -> hitCircle(position(), 6.0, a.damageMul, 1.0, 0.2, null);
            default -> { }
        }
    }

    // ------------------------------------------------------------------ acertos
    private boolean isValidVictim(LivingEntity e) {
        if (e == this || !e.isAlive() || isAlliedTo(e) || e instanceof SharkWarriorEntity) return false;
        if (e == getTarget()) return true;
        return e instanceof Player p && !p.isCreative() && !p.isSpectator();
    }

    private void hurtVictim(LivingEntity e, float mul, double kb, double lift) {
        float dmg = (float) getAttributeValue(Attributes.ATTACK_DAMAGE) * mul;
        if (e.hurt(damageSources().mobAttack(this), dmg)) {
            e.knockback(kb, getX() - e.getX(), getZ() - e.getZ());
            if (lift > 0) {
                Vec3 d = e.getDeltaMovement();
                e.setDeltaMovement(d.x, Math.max(d.y, lift), d.z);
            }
            e.hurtMarked = true;
        }
    }

    private int hitCone(double range, double angleDeg, float mul, double kb, double lift, @Nullable Consumer<LivingEntity> extra) {
        Vec3 look = Vec3.directionFromRotation(0, getYRot());
        double cosHalf = Math.cos(Math.toRadians(angleDeg / 2.0));
        int hits = 0;
        List<LivingEntity> list = level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(range + 1, 1.5, range + 1), this::isValidVictim);
        for (LivingEntity e : list) {
            double dx = e.getX() - getX(), dz = e.getZ() - getZ();
            double h = Math.sqrt(dx * dx + dz * dz);
            if (h - e.getBbWidth() / 2.0 > range) continue;
            if (h > 0.01 && (look.x * dx + look.z * dz) / h < cosHalf) continue;
            hurtVictim(e, mul, kb, lift);
            if (extra != null) extra.accept(e);
            hits++;
        }
        return hits;
    }

    private int hitCircle(Vec3 center, double radius, float mul, double kb, double lift, @Nullable Consumer<LivingEntity> extra) {
        int hits = 0;
        net.minecraft.world.phys.AABB box = new net.minecraft.world.phys.AABB(center, center).inflate(radius, 2.0, radius);
        for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class, box, this::isValidVictim)) {
            double dx = e.getX() - center.x, dz = e.getZ() - center.z;
            if (Math.sqrt(dx * dx + dz * dz) - e.getBbWidth() / 2.0 > radius) continue;
            hurtVictim(e, mul, kb, lift);
            if (extra != null) extra.accept(e);
            hits++;
        }
        return hits;
    }

    private int hitLine(Vec3 dir, double length, double width, float mul, double kb, double lift) {
        int hits = 0;
        Vec3 start = position();
        net.minecraft.world.phys.AABB box = getBoundingBox().inflate(length, 1.5, length);
        for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class, box, this::isValidVictim)) {
            Vec3 rel = e.position().subtract(start);
            double along = rel.x * dir.x + rel.z * dir.z;
            if (along < -0.5 || along > length) continue;
            double side = Math.abs(rel.x * dir.z - rel.z * dir.x);
            if (side - e.getBbWidth() / 2.0 > width) continue;
            hurtVictim(e, mul, kb, lift);
            hits++;
        }
        return hits;
    }

    // ------------------------------------------------------------------ dano, defesa, furia
    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (getAttack() == Attack.GUARD) amount *= 0.25F;
        if (!level().isClientSide && amount > 0 && getAttack() == Attack.NONE && globalCooldown < 10
                && source.is(DamageTypeTags.IS_PROJECTILE) && random.nextFloat() < 0.5F) {
            startAttack(Attack.GUARD);
        }
        boolean result = super.hurt(source, amount);
        if (result && !level().isClientSide && !isEnraged() && isAlive() && getHealth() <= getMaxHealth() * 0.5F) {
            pendingEnrageRoar = true;
        }
        return result;
    }

    private void applyEnrage() {
        this.entityData.set(ENRAGED, true);
        AttributeInstance speed = getAttribute(Attributes.MOVEMENT_SPEED);
        if (speed != null && speed.getModifier(ENRAGE_SPEED_ID) == null) {
            speed.addTransientModifier(new AttributeModifier(ENRAGE_SPEED_ID, "enrage_speed", 0.2D, AttributeModifier.Operation.MULTIPLY_TOTAL));
        }
        AttributeInstance dmg = getAttribute(Attributes.ATTACK_DAMAGE);
        if (dmg != null && dmg.getModifier(ENRAGE_DAMAGE_ID) == null) {
            dmg.addTransientModifier(new AttributeModifier(ENRAGE_DAMAGE_ID, "enrage_damage", 0.3D, AttributeModifier.Operation.MULTIPLY_TOTAL));
        }
    }

    @Override
    protected void tickDeath() {
        ++this.deathTime;
        if (this.deathTime >= 40 && !this.level().isClientSide() && !this.isRemoved()) {
            this.level().broadcastEntityEvent(this, (byte) 60);
            this.remove(Entity.RemovalReason.KILLED);
        }
    }

    // ------------------------------------------------------------------ sons de vida
    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return getAttack() == Attack.GUARD ? ModSounds.GUARD.get() : ModSounds.HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.DEATH.get();
    }

    @Override
    protected void playStepSound(BlockPos pos, BlockState state) {
        // os passos tocam pelas keyframes de som da animacao
    }

    // ------------------------------------------------------------------ GeckoLib
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.shark_warrior.idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.shark_warrior.walk");
    private static final RawAnimation RUN = RawAnimation.begin().thenLoop("animation.shark_warrior.run");
    private static final RawAnimation SWIM = RawAnimation.begin().thenLoop("animation.shark_warrior.swim");
    private static final RawAnimation SWIM_IDLE = RawAnimation.begin().thenLoop("animation.shark_warrior.swim_idle");
    private static final RawAnimation HURT = RawAnimation.begin().then("animation.shark_warrior.hurt", Animation.LoopType.PLAY_ONCE);
    private static final RawAnimation DEATH = RawAnimation.begin().then("animation.shark_warrior.death", Animation.LoopType.HOLD_ON_LAST_FRAME);

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "main", 3, this::predicate)
                .setSoundKeyframeHandler(this::onSound)
                .setParticleKeyframeHandler(this::onParticle));
    }

    private PlayState predicate(AnimationState<SharkWarriorEntity> state) {
        SharkWarriorEntity e = state.getAnimatable();
        if (e.isDeadOrDying()) return state.setAndContinue(DEATH);
        Attack a = e.getAttack();
        if (a != Attack.NONE && a.raw != null) return state.setAndContinue(a.raw);
        if (e.hurtTime > 0) return state.setAndContinue(HURT);
        boolean moving = state.isMoving();
        if (e.isInWater()) return state.setAndContinue(moving ? SWIM : SWIM_IDLE);
        if (moving) return state.setAndContinue(e.isAggressive() ? RUN : WALK);
        return state.setAndContinue(IDLE);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }

    // keyframes de som (tocam no cliente, sincronizadas com a animacao)
    private void onSound(SoundKeyframeEvent<SharkWarriorEntity> event) {
        SharkWarriorEntity e = event.getAnimatable();
        SoundEvent sound = ModSounds.byName(event.getKeyframeData().getSound());
        if (sound == null || !e.level().isClientSide) return;
        String name = event.getKeyframeData().getSound();
        float vol = name.endsWith("roar_loud") || name.endsWith("slam") || name.endsWith("shockwave") ? 2.2F
                : name.endsWith("roar") ? 1.8F : name.endsWith("step") ? 0.9F : 1.2F;
        float pitch = 0.92F + e.random.nextFloat() * 0.16F;
        if (isEnraged()) pitch *= 0.9F;
        e.level().playLocalSound(e.getX(), e.getY(), e.getZ(), sound, SoundSource.HOSTILE, vol, pitch, false);
    }

    // keyframes de particulas (efeitos visuais)
    private void onParticle(ParticleKeyframeEvent<SharkWarriorEntity> event) {
        SharkWarriorEntity e = event.getAnimatable();
        if (!e.level().isClientSide) return;
        Level lvl = e.level();
        Vec3 look = Vec3.directionFromRotation(0, e.getYRot());
        Vec3 side = new Vec3(-look.z, 0, look.x);
        double x = e.getX(), y = e.getY(), z = e.getZ();
        RandomSource r = e.random;
        switch (event.getKeyframeData().getEffect()) {
            case "slash_arc" -> {
                for (int i = -5; i <= 5; i++) {
                    Vec3 p = new Vec3(x, y + 1.3, z).add(look.scale(2.8 - Math.abs(i) * 0.12)).add(side.scale(i * 0.45));
                    lvl.addParticle(i == 0 ? ParticleTypes.SWEEP_ATTACK : ParticleTypes.BUBBLE_POP, p.x, p.y, p.z, 0, 0, 0);
                    lvl.addParticle(ParticleTypes.BUBBLE, p.x, p.y, p.z, look.x * 0.2, 0.05, look.z * 0.2);
                }
            }
            case "slam_burst" -> {
                Vec3 c = new Vec3(x, y + 0.2, z).add(look.scale(3.0));
                lvl.addParticle(ParticleTypes.EXPLOSION, c.x, c.y + 0.5, c.z, 0, 0, 0);
                for (int i = 0; i < 40; i++) {
                    lvl.addParticle(i % 2 == 0 ? ParticleTypes.BUBBLE : ParticleTypes.CLOUD, c.x, c.y, c.z,
                            (r.nextDouble() - 0.5) * 0.7, r.nextDouble() * 0.5, (r.nextDouble() - 0.5) * 0.7);
                }
            }
            case "shock_ring" -> {
                for (int ring = 1; ring <= 3; ring++) {
                    for (int deg = 0; deg < 360; deg += 12) {
                        double rad = Math.toRadians(deg);
                        double dx = Math.cos(rad), dz = Math.sin(rad);
                        lvl.addParticle(ring == 1 ? ParticleTypes.CLOUD : ParticleTypes.BUBBLE_POP,
                                x + dx * ring, y + 0.3, z + dz * ring, dx * 0.35 * ring, 0.05, dz * 0.35 * ring);
                    }
                }
                lvl.addParticle(ParticleTypes.EXPLOSION_EMITTER, x, y + 0.5, z, 0, 0, 0);
            }
            case "bubble_trail" -> {
                for (int i = 0; i < 18; i++) {
                    lvl.addParticle(ParticleTypes.BUBBLE, x + (r.nextDouble() - 0.5) * 1.6, y + r.nextDouble() * 2.4,
                            z + (r.nextDouble() - 0.5) * 1.6, -look.x * 0.1, 0.08, -look.z * 0.1);
                }
            }
            case "roar_bubbles" -> {
                Vec3 mouth = new Vec3(x, y + 2.1, z).add(look.scale(1.2));
                lvl.addParticle(ParticleTypes.SONIC_BOOM, mouth.x, mouth.y, mouth.z, 0, 0, 0);
                for (int i = 0; i < 60; i++) {
                    lvl.addParticle(i % 3 == 0 ? ParticleTypes.NAUTILUS : ParticleTypes.BUBBLE, mouth.x, mouth.y, mouth.z,
                            look.x * (0.2 + r.nextDouble() * 0.4) + (r.nextDouble() - 0.5) * 0.2, (r.nextDouble() - 0.3) * 0.25,
                            look.z * (0.2 + r.nextDouble() * 0.4) + (r.nextDouble() - 0.5) * 0.2);
                }
            }
            case "blood_bubble" -> {
                Vec3 mouth = new Vec3(x, y + 2.0, z).add(look.scale(1.5));
                for (int i = 0; i < 8; i++) {
                    lvl.addParticle(ParticleTypes.DAMAGE_INDICATOR, mouth.x, mouth.y, mouth.z, 0, 0.1, 0);
                    lvl.addParticle(ParticleTypes.BUBBLE, mouth.x, mouth.y, mouth.z, (r.nextDouble() - 0.5) * 0.2, 0.1, (r.nextDouble() - 0.5) * 0.2);
                }
            }
            default -> { }
        }
    }

    // particulas ambiente (bolhas nos corais, brilho dos olhos do peito)
    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide && isAlive()) {
            if (isInWater() && random.nextInt(8) == 0) {
                level().addParticle(ParticleTypes.BUBBLE, getX() + (random.nextDouble() - 0.5), getY() + 2.2 + random.nextDouble() * 0.6,
                        getZ() + (random.nextDouble() - 0.5), 0, 0.06, 0);
            }
            if (random.nextInt(14) == 0) {
                Vec3 look = Vec3.directionFromRotation(0, getYRot());
                level().addParticle(ParticleTypes.NAUTILUS, getX() + look.x * 0.5, getY() + 1.65, getZ() + look.z * 0.5,
                        look.x * 0.3, 0.1, look.z * 0.3);
            }
        }
    }
}
