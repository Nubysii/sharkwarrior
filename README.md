# Guerreiro Tubarão de Coral (Forge 1.20.1 + GeckoLib 4)

Mob anfíbio baseado na imagem de referência: tubarão guerreiro com armadura de prismarinho, corais nas costas e ombros,
olhos de guardião brilhando no peito, cauda e machado de prismarinho/obsidiana.

## Compilar
Requisitos: JDK 17, acesso à internet (Forge e GeckoLib são baixados pelo Gradle).

    gradle wrapper            # só na primeira vez, se não houver ./gradlew
    ./gradlew build           # jar em build/libs/sharkwarrior-1.0.0.jar
    ./gradlew runClient       # abre o jogo de teste

Instalar: coloque o jar + **GeckoLib 4.4.x (1.20.1)** na pasta `mods` (Epic Fight é opcional).
`geckolib_version` fica em `gradle.properties` (4.4.9); se não existir no repositório, use a 4.4.x mais recente.

## Testar
    /summon sharkwarrior:shark_warrior
Ovo de spawn na aba "Ovos de geração". Também nasce em oceano profundo (`data/.../biome_modifier`).

## O que tem
- **Modelo** 3D (132 cubos, 28 ossos, 256x256) + textura pixel-art + máscara de brilho (olhos do peito).
- **18 animações**: idle, walk, run, swim, swim_idle, guard, hurt, roar, death e o moveset de combate:
  slash_h, slash_v, overhead, spin, thrust, tail_whip, bite, ground_slam, charge.
- **IA**: anfíbio (nada em 3D, anda em terra), escolhe golpes por distância/ângulo/cooldown/peso,
  defende de projéteis, **enfurece com 50% de vida** (rugido + mais velocidade/dano/menos cooldown).
- **Dano sincronizado** com os ticks de impacto de cada animação (cone, círculo, linha), efeitos de status, mordida que cura.
- **18 sons** sintetizados (passos, nado, golpes, rugidos, morte...), legendas pt-BR/en, partículas por keyframe.
- Loot (prismarinho, blocos de coral, coração do mar, concha de náutilo) e spawn em oceano profundo.

## Epic Fight (importante)
O mob **funciona junto com o Epic Fight** (o mod é opcional na dependência): os golpes usam dano normal de mob,
então esquiva, guarda e armas do Epic Fight reagem a ele. **Porém o Epic Fight não renderiza modelos GeckoLib**:
o "mob patch" por datapack só reaproveita as malhas/animações do próprio Epic Fight (biped), o que trocaria o visual
do tubarão. Para o moveset rodar *dentro* do motor do Epic Fight seria preciso exportar este modelo e as animações
no formato do Epic Fight (exportador do Blender) e registrar a malha via API — não incluído aqui.

## Regenerar assets
`tools/` tem os scripts em Python que geram modelo, textura, animações e sons (`python3 gen_model.py out`, etc.).
