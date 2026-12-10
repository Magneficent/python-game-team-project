좀비 에셋 - 플레이어 화풍 버전
==============================
기준: assets/images/game/characters/*_walk.png 와 같은 형식
- 시트 한 장 = 동작 하나. 줄 순서: 아래 / 위 / 왼쪽 / 오른쪽 (오른쪽은 왼쪽 좌우 반전)
- 가로로 프레임이 이어짐. 도트 1:1 (확대 없음)
- 그림자는 플레이어처럼 따로: zombie_shadow.png(34x12), zombie_shadow_large.png(42x14),
  bosses/boss_shadow_2x2.png(70x22), bosses/boss_shadow_3x3.png(106x34)
- 각 폴더의 hit_flash/ : 같은 크기의 50% 흰 실루엣 (피격 시 원본 위에 겹쳐 그림)
- 타일 1칸 = 40px 로 가정 (플레이어 프레임 폭). 범위 이펙트 크기도 이 기준

[일반 좀비 12종] 프레임 40x44
폴더            동작(프레임 수)                                       이벤트 프레임(0부터)
base_melee      walk5  attack7  death8                                 공격 타격 4
base_ranged     walk5  attack7  death8                                 덩어리 발사 4
player_melee    walk5  attack7  death8                                 할퀴기 3, 물기 5
player_ranged   walk5  attack7  death8                                 산성 침 발사 3
armored         walk5  attack7  death8                                 펀치 타격 3
transport       walk5  special8  death8                                둘 다 4에서 터짐 → 좀비 5마리 스폰
artillery       walk5  attack8  death8                                 포자탄 발사 4
sniper          walk5  attack8  death8                                 충전 2~4, 발사 5
bomber          walk5  special6(퓨즈 루프)  attack8  death8            자폭 폭발 4 / 처치 시 폭발 2
charger         walk5  attack7  special_start7  special_loop4(루프)  death8   펀치 타격 3
gunner          walk5  attack4(연사 루프)  death8                       총구 섬광 0, 2
sludge          walk5  attack7  death8                                 투척 4
※ walk, 루프 표시된 것은 반복 재생 / 나머지는 1회 재생, death는 마지막 프레임 유지
※ transport·bomber는 터진 뒤 프레임에 파편만 남음

[일반 좀비 이펙트] effects/  (가로 시트, 프레임 크기 = 높이 기준 정사각 or 아래 표기)
concrete_chunk_fly 16x16 x4 / concrete_chunk_hit 24x24 x6
acid_glob_fly 12x12 x4 / acid_glob_hit 24x24 x6
spore_bomb_fly 14x14 x4 / spore_bomb_explode_r2tile 164x164 x8 (반경 2타일=80px)
bone_spike_fly 16x8 x2 / bone_spike_hit 20x20 x6
bomber_explosion_r2tile 164x164 x8
charger_path_segment 40x22 x6 (오른쪽 방향, 가로로 8개 이어 붙임, 루프)
gunner_bullet_fly 12x6 x2 / gunner_bullet_hit 16x16 x6
sludge_glob_fly 14x14 x4 / sludge_glob_hit_structure 24x24 x6
sludge_puddle_r2tile_appear 164x164 x8 / _loop x6 / _fade x6
※ 날아가는 투사체는 모두 오른쪽을 향함 → 진행 방향으로 회전 / 원형 범위 이펙트는 중심 기준

[보스] bosses/
생체 전함 warship/  본체 120x132 (3x3타일)
  warship_body_move5  stagger6  death8
  turret/  요격 포탑 40x40, 16방향(dXXXX = 각도x10, 0=오른쪽 900=아래 1800=왼쪽 2700=위)
           idle4 fire4(루프, 섬광 0·3) disabled4(루프, 회색) off(1장) death8(마지막 빈 프레임)
           기준점(부착점에 맞출 픽셀) = (20, 27)
  cannon/  포격포 40x40, 16방향: idle4 fire8(발사 3) death8(마지막 빈 프레임), 기준점 = (20, 32)
  warship_mounts.json : 방향 → move/stagger → 프레임별 front/back/left/right/cannon 의 x,y(본체 프레임 안 픽셀)와
                        z("front"=본체 위에, "back"=본체 아래에 그림)
  → 부품 그리는 위치 = 부착점 - 기준점. 사망 시 각 부착점에서 turret_death / cannon_death 재생

독성 둥지 toxic_nest/  둥지 120x132, 분열체 80x88
  nest_move5 attack7(분출 3) summon8(자폭형 스폰 4) stagger6 death8(5에서 갈라짐 → 알파 왼쪽·베타 오른쪽 생성) emerge10(등장)
  split_alpha_*, split_beta_*: spawn6 move5 attack7(분출 3) fuse6(루프, 무적 테두리 깜빡임) explode8(폭발 4)

철갑 파쇄자 iron_crusher/  80x88 (2x2타일)
  crusher_move5 attack7(타격 4) charge_start7 charge_loop4(루프) stun6(루프) death8
  plates/crusher_plate1~3_<동작>.png : 장갑판 레이어(본체 시트와 크기·프레임 동일) → 남은 장갑판만 본체 위에 겹침
  berserk/ : 광폭화 6동작 (장갑판 없음)

[보스 이펙트] bosses/effects/
warship_spore_shell_fly 16x16 x4 / warship_spore_shell_explode_r2tile 164x164 x8
turret_shard_fly 12x6 x2 / turret_shard_hit 16x16 x6
acid_fan_nest_telegraph_track / _locked 181x280 x6 (루프), acid_fan_nest_spray 181x280 x8
acid_fan_split_telegraph_track / _locked 161x250 x6, acid_fan_split_spray 161x250 x8
  → 부채꼴은 오른쪽 방향, 회전 기준점 = 이미지 왼쪽 가운데(본체 중심). 100도, 본체 가장자리부터 3타일
split_fuse_range_r2_5tile 204x204 x6 (루프) / split_explosion_r2_5tile 204x204 x8
nest_emerge_crater_fade 120x132 x6 (둥지와 같은 기준, 둥지 아래에 깔기)
plate_break 50x50 x6
crusher_charge_path_2tile_segment_track / _locked 40x82 x6 (오른쪽 방향, 12개 이어 붙임)
