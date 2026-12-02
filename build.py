#!/usr/bin/env python3
"""Build src/data.js from data-src (OSM extract + Mountain Project pages)."""
import json, math, re, heapq, glob, os, html, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'data-src')
mp = json.load(open(os.path.join(SRC, 'mp.json')))
mp.update(json.load(open(os.path.join(SRC, 'mp_more.json'))))
mp.update(json.load(open(os.path.join(SRC, 'mp_boulders.json'))))
osm = json.load(open(os.path.join(SRC, 'osm.json')))['elements']
roads = json.load(open(os.path.join(SRC, 'roads.json')))['elements']

P1 = {'key': 'p1', 'name': 'First Pullout（Calico I）', 'short': '第一停车点', 'lat': 36.14648, 'lng': -115.43165}
P2 = {'key': 'p2', 'name': 'Second Pullout（Calico II）', 'short': '第二停车点', 'lat': 36.15182, 'lng': -115.43752}

# Calico Basin lots: outside the Scenic Drive, reached by Calico Basin Road (no fee station)
PK = {'key': 'pk', 'name': 'Kraft Mountain 停车场', 'short': 'Kraft 停车场', 'lat': 36.15680, 'lng': -115.42107, 'basin': True}
PR = {'key': 'pr', 'name': 'Red Spring 停车场', 'short': 'Red Spring 停车场', 'lat': 36.14689, 'lng': -115.41875, 'basin': True}
PULLS = [P1, P2, PK, PR]

# ---------- crag config (Chinese notes are written from the Mountain Project texts) ----------
CRAGS = [
 dict(key='classic-rock-wall', pull='p1', zh='Classic Rock Wall', walk='约 5 分钟',
      sun='走廊内右墙（SW 区）朝东北，几乎全天阴；左墙（NE 区）朝南，大半天晒。四面有墙挡风。',
      way='下停车场台阶后一直靠右，朝 Viagra Towers 走；过了它再往东约 90 米就是走廊入口。面向走廊：左手是 Left (NE)，右手是 Right (SW)。'),
 dict(key='upper-rift', pull='p1', zh='Upper Rift', walk='约 10 分钟',
      sun='上午阴，大约 10–11 点以后晒。',
      way='在 Rift 走廊尽头翻过卡住的大石堆（要手脚并用）；不想翻的话从走廊右侧外面绕，贴着 Bowling Ball Wall 下面走上去。左边容易、中间中等、右边最难。再往前 1 分钟略低处就是 Classic Rock Upper。'),
 dict(key='cactus-massacre', pull='p1', zh='Cactus Massacre', walk='约 10 分钟',
      sun='上午中段以后一直晒。灰色陡墙。',
      way='从停车场直着下坡走到 Circus Cliff 脚下，从这面墙的右端沿石板和大石往上；横过一条沟、再上一小段石板坡，岩壁就在左手边，紧挨一条大冲沟的左侧。'),
 dict(key='civilization-crag', pull='p1', zh='Civilization Crag', walk='10–15 分钟',
      sun='标志是一个朝西北的黑色大内角，上午阴、下午晒。从停车场就能看到。',
      way='主路第一次分岔走右下，从 Circus Wall 右边的缺口上去；之后保持高度向东横切，方向大致和公路平行，中途过一两条冲沟，直到看见一面朝西北的黑色岩壁，它在 Black Hole 那块大陡板的下方。'),
 dict(key='watchtower', pull='p1', zh='Watchtower', walk='约 22 分钟',
      sun='Alcove 和 Lone Pine Wall 朝西，下午晒；The Chasm 烟囱里几乎全天阴。建议戴头盔。',
      way='先按 Civilization Crag 走到岩壁，钻进主墙左边的窄槽（槽里有 Mongol Hoarde 5.10a），到顶穿过一个乱石垭口；过垭口后横过一条沟，向左上方斜着走约 5 分钟到 Watchtower 脚下（Sand Whispers 那条钝棱的起点，周围有很多桶形仙人掌）。Alcove 和 Lone Pine Wall 在 Watchtower 最右线再往右约 15 米。'),
 dict(key='dantes-wall', pull='p1', zh="Dante's Wall", walk='约 20 分钟',
      sun='高墙，位置隐蔽，从停车场看不到。',
      way='先按 Civilization Crag 走，从窄槽线路下方继续往上，跟着石堆标记向东上坡穿过一个缺口；一直向东到 The Chasm，到那面墙后顺着岩体往下绕过去，直到一条又短又陡的窄槽，爬上去就到。这是第一停车点最靠东的岩壁。'),
 dict(key='black-corridor', pull='p2', zh='Black Corridor', walk='5–10 分钟（约 500 米，爬升 15 米）',
      sun='除正午阳光直射进走廊外基本全天阴，挡风，全年可爬。人非常多。',
      way='沿停车场的步道下到下面的冲沟，顺冲沟走，翻过一片光滑石板（经过几个水坑）到第二条沙质冲沟；横过它，再翻过另一道石板棱，进入一条窄冲沟，顺着走到走廊下层入口。下层走到头翻过一堆大石就是上层；上层再往上是 Heat Wave Wall。'),
 dict(key='stone-wall', pull='p2', zh='Stone Wall', walk='15–20 分钟',
      sun='朝东，上午有太阳。比 Black Corridor 清静。',
      way='前半段和去 Black Corridor 一样。到了那片平坦的沙地后向左转（朝通往 Sweet Pain 的沟），走 15–30 米、还在沙地里时找第二个向左的岔口；这条小路看上去走 30 米就要被灌木堵死，其实很快上到岩石，进一条窄沟。窄沟会向右拐 90 度，上去就是 Stone Wall 的左端，线路都在左手边。在沙地直走不拐的话是去 Black Corridor。'),
 dict(key='great-red-book', pull='p2', zh='Great Red Book', walk='20–25 分钟',
      sun='朝西的大石板，中午以后暴晒。从停车场能看到，在 Hunter S. Thompson Dome 的右上方。',
      way='先走到 Black Corridor，穿过走廊后向右急转，上一条贴着 Hunter S. Thompson Dome 下方的斜坡；过了 Dome 和 Poser Crag 后向左上乱石坡，到岩壁脚下。注意：招牌线 Great Red Book 本身是 2 段的 5.8 传统攀，不是运动攀。'),
 # ---- every other First / Second Pullout area with sport routes (more=True: hand-picked crags above claim shared sub-areas first) ----
 dict(key='rift', pull='p1', more=True, zh='The Rift', walk='约 5 分钟',
      sun='上午阴、下午晒；走廊底部只有中午前后晒半小时到一小时。50 米绳加 10 把快挂够用。',
      way='沿主土路直着下去，稍偏右下到 Circus Wall 下面的冲沟；在沟里向右、贴右侧走到快尽头，从灌木丛缺口钻到沟的左侧（Flying Whale 下方），贴左墙走约 6 米就是 Rift 走廊入口。Upper Rift 单独列出。'),
 dict(key='circus-cliff', pull='p1', more=True, zh='Circus Cliff', walk='约 3 分钟',
      sun='上午中段到傍晚一直晒，位置低，挡一部分风。',
      way='从停车场用最直接的路线往右下走到下面冲沟的最低点，沟里那面带巨大天然拱的墙就是。全程下坡，几分钟。'),
 dict(key='dog-wall', pull='p1', more=True, zh='Dog Wall', walk='约 5 分钟',
      sun='朝东南，上午中段以后暴晒，适合冷天。离停车场近，游客多。',
      way='沿步道下到那片观景石，向右（东）下到冲沟；顺沟往上游（西）走到一条南北向的支沟，右转进支沟约 20 米，右手第一条能出去的小沟上去就是。'),
 dict(key='tuna-and-chips-wall', pull='p1', more=True, zh='Tuna and Chips Wall',
      sun='线路较长，混有传统和顶绳线。',
      way='按 Dog Wall 的走法进支沟，但不拐出去，继续沿支沟往上走到底就是。'),
 dict(key='fixx-cliff', pull='p1', more=True, zh='Fixx Cliff',
      sun='朝西南，上午晚些以后晒。以传统攀为主，运动攀只有几条。',
      way='按 Dog Wall 的走法，但一直走到那条小沟的顶上；沟口开成一片平台，右手边就是 Fixx Cliff。'),
 dict(key='oasis', pull='p1', more=True, zh='The Oasis',
      sun='左墙和上层到傍晚前都晒，右墙中午前阴；下午一早两边都晒。比较挡北风。',
      way='按 Tuna and Chips Wall 走，沿经过 Dog Wall 和 Fixx Cliff 的那条乱石沟上去；快到墙下时，右上方的走廊就是。左右两侧都能爬上去（左边五级、右边四级攀爬），下来时倒攀或用左墙的双挂片锚点下降。'),
 dict(key='tiger-stripe-wall', pull='p1', more=True, zh='Tiger Stripe Wall', walk='3–5 分钟',
      sun='冬天大半天晒。浅色带斜条纹的岩壁，四条线基本都是 5.10。',
      way='从第一停车点往左下看，那面浅色、条纹层层错开的岩壁就是，是离停车场最近的大岩壁；顺一条小路朝它往左下走。'),
 dict(key='slab', pull='p1', more=True, zh='The Slab',
      sun='大石板，5.5–5.10，多数偏容易，适合入门领攀。',
      way='下坡到岔口（有路标）走左边；到一条小冲沟时小路急转左，你要往右上坡，右手边是虎纹墙（Tiger Stripe Wall）。坡顶接上一条清楚的山脊小路，右边是一条大冲沟，The Slab 就在附近。也可以先到 Tuna and Chips Wall，脚下往左走到一道大水痕，那是 The Slab 的最右端。'),
 dict(key='panty-wall', pull='p1', more=True, zh='Panty Wall',
      sun='大部分朝西南，上午中段以后晒。很受欢迎，中等难度线多。',
      way='沿步道下到观景石，左转（西）跟着小路下坡穿过冲沟、再上坡。The Hamlet、The J Wall、Amusement Park 都在路上，The Office 和 Great Red Roof 再往前几分钟。'),
 dict(key='amusement-park', pull='p1', more=True, zh='Amusement Park', walk='约 15 分钟',
      sun='朝北，下午 1 点左右以后阴，冬天冷、天热时舒服。入门运动攀，几条线共用带钩的锚点。',
      way='按 Panty Wall 走，在长坡顶左转之前往右下看，有一条短的白色石坡下到 Panty Wall 下面的沟里，直通 Amusement Park（就在 Panty Wall 正下方、和它面对面）。'),
 dict(key='hamlet', pull='p1', more=True, zh='The Hamlet', walk='15–20 分钟',
      sun='5.5–5.10 的中等线集中，岩石经过多年攀爬已经比较干净，适合新手和进阶。',
      way='下坡到一半在岔口左转，继续下到冲沟最低点；再往右上坡，穿过几条交错的小路，右手是虎纹墙。坡顶接上山脊小路，右边是一条大冲沟；从山脊上能看到右边这面墙，左侧有明显内凹的拱，下面黑色的是 The J Wall。最直接是穿过前面长着灌木的冲沟（会经过攀岩协会放的便袋箱），再上去就到墙脚。'),
 dict(key='j-wall', pull='p1', more=True, zh='The J Wall', walk='15–20 分钟',
      sun='朝西南，上午中段以后晒，挡风，适合冷天。可以和 The Hamlet、Panty Wall 连着爬。',
      way='按 The Hamlet 走，这面墙就是 The Hamlet 正下方那片黑色岩面。右侧几条顶绳线要走到 The Hamlet 墙脚，在它右边的斜坡上找锚点。'),
 dict(key='office', pull='p1', more=True, zh='The Office',
      sun='大部分朝西南，上午中段以后晒。',
      way='按 Panty Wall 走，到墙的左侧后继续经过 Panty Mime 那块石板的左边，目标是一块大石后面藏着的小岩壁。'),
 dict(key='great-red-roof-area', pull='p1', more=True, zh='Great Red Roof',
      sun='一道水平大屋檐，中间有一条细裂缝。',
      way='在 Panty Wall 和 Panty Prow 的左上方。从 Panty 那道棱的任意一侧爬一条红色岩石里的沟缝上去，从左侧（面向岩壁）上去可能更容易。'),
 dict(key='ultraman-wall', pull='p1', more=True, zh='Ultraman Wall',
      sun='晒的大石板，以 5.7–5.9 为主，保护距离远，要会踩石板；有的线要带少量装备和两根绳。',
      way='按 Panty Wall 走，跟小路出停车场往西，上坡再下到沟里，然后在大石之间找路往上坡走，目标是那面有“笑脸”横台的岩壁。'),
 dict(key='wall-of-death', pull='p1', more=True, zh='Wall of Death', walk='约 15 分钟',
      sun='线路 12–15 米，挂片密，岩石不错（名字是玩笑）。',
      way='按 Ultraman Wall 走，这面墙就在 Ultraman 的正下方。'),
 dict(key='newcastle-crag', pull='p1', more=True, zh='Newcastle Crag', walk='约 15 分钟',
      sun='朝东北，上午中段以后阴。底部岩石较碎，上部干净；顶绳线多。',
      way='差不多在两个停车点正中间。按 The Hamlet 走，在往右上爬向 The Hamlet 之前，留在低处靠左的冲沟里，钻进那条窄沟；墙就在 Ultraman Wall 正下方、Tsunami Wall 右边的沟底。'),
 dict(key='iron-man-wall', pull='p1', more=True, zh='Iron Man Wall', walk='约 20 分钟',
      sun='正朝南，大部分季节全天晒。灰色岩石、右边有一道朝右的内角，和 Ultraman 大石板差不多高、在它左边几十米。',
      way='按 Newcastle Crag 走，到它前面的冲沟后往正北（上坡）看，有一面布满大洞的破碎岩壁就是，再往上爬约 5 分钟到墙脚。'),
 dict(key='trundle-wall', pull='p1', more=True, zh='Trundle Wall',
      sun='朝西南，上午中段以后晒。爬的人少，岩石还没爬干净，有易碎处，挂片可能老旧，按探险性质对待。',
      way='按 Newcastle Crag 走，然后往北沿石坡和小沟爬上去，从右侧下到墙脚。也可以从第二停车点走：经过 Tsunami Wall 左边继续往上爬，从左侧到墙脚。'),
 dict(key='janes-wall', pull='p1', more=True, zh="Jane's Wall",
      sun='上午中段以后晒，招风。陡线多，5.10–5.12+。',
      way='按 Trundle Wall 或 Iron Man Wall 走，从两面墙之间的缺口继续往上就到。'),
 dict(key='tsunami-wall', pull='p1', more=True, zh='Tsunami Wall', walk='10–15 分钟（约 800 米）',
      sun='上午晚些到太阳落山一直晒。短而抠的线，在一块外倾的黑色岩面上。',
      way='从两个停车点过去差不多远，第一停车点车位多，一般停这边。沿主步道（Calico Hills Trail）往左下、朝西北走，上大坡后一直走最高的那条岔路；看到墙、走到和墙最右端平行时，从右边一块石板下去，穿过冲沟、上石板到墙的左端。'),
 dict(key='meat-puppets-wall', pull='p1', more=True, zh='Meat Puppets Wall', walk='15–20 分钟',
      sun='朝南偏西南，上午中段以后暴晒。下半黑、上半浅的双色岩壁。Dog Wall 人太多时的好去处。',
      way='按 Cactus Massacre 走，到它墙脚后往左（西北）沿最好走的路线往上到墙脚。'),
 dict(key='cactus-corridor', pull='p1', more=True, zh='Cactus Corridor',
      sun='走廊里阴凉。',
      way='从 Cactus Massacre 最左边那条线再往左走六七米，就是一条又深又大的走廊入口；线路都在左墙上，从入口开始。'),
 dict(key='chuck-wall', pull='p1', more=True, zh='Chuck Wall',
      sun='黑色岩面朝向停车场；顶上右侧蹲着一块显眼的大石，从停车场就能看到。运动、混合、传统都有。',
      way='先到 Cactus Massacre，往左经过 Cactus Corridor 和 Meat Puppets Wall；在去 Meat Puppets 的攀爬处继续往左（西北）再上约 15 米，就到墙的右端。'),
 dict(key='sundial-wall', pull='p1', more=True, zh='The Sundial（岩壁）',
      sun='上午阴，中午以后晒。短而陡的黑墙，目前两条线。',
      way='从 Cactus Massacre 右端沿冲沟往上约 15 米，右手边那面漂亮的陡黑墙就是。'),
 dict(key='childs-play-wall', pull='p1', more=True, zh="Child's Play Wall",
      sun='朝东南，大半天晒，傍晚前后转阴。5.5–5.8，岩面点多。',
      way='从 Cactus Massacre 右端沿宽冲沟往上，经过右侧的 The Sundial 黑墙，再往上二三十米左手边就是。'),
 dict(key='universal-city', pull='p1', more=True, zh='Universal City', walk='约 15 分钟',
      sun='朝西，上午阴、下午晒，有点招风。5.10+ 到 5.12，偏抠、偏耐力。人很少，还有些沙和碎石。',
      way='按 Cactus Massacre 走，从墙右侧的冲沟往上，先经过右手的 The Sundial，再经过左手的 Child\'s Play Wall，再往上爬几分钟，右手边就是。'),
 dict(key='climb-bomb', pull='p1', more=True, zh='Climb Bomb',
      sun='朝西南，清晨阴、下午全晒。两条传统、两条重新打了挂片的运动线，人少。',
      way='按 Cactus Massacre 走，到墙脚后沿它右边的冲沟往上一点，横过石板走到那块竖着的大石块。'),
 dict(key='velvet-elvis', pull='p1', more=True, zh='Velvet Elvis',
      sun='右边几条朝南，大半天晒；左边几条在朝西的沟里，上午阴、下午晒。',
      way='按 Climb Bomb 走，这面墙在再往前一点、更高的那条沟里，黑色岩面很好。'),
 dict(key='black-hole', pull='p1', more=True, zh='The Black Hole',
      sun='阴凉，墙脚热天也凉快。适合在 Velvet Elvis、Cactus Massacre 附近热身。',
      way='在 Civilization Crag 的左上方。从停车场直着下，右转顺台阶似的小路经过 Circus Wall（大拱）下到冲沟；走左边的窄走廊，穿过一条只容肩宽的缝，出来后是简单的攀爬；不久向左上穿过一点灌木，上到一条向东的宽台和小路，顺着走很快就到。从墙的左侧上去再下到“洞”里。'),
 dict(key='amigos-wall', pull='p1', more=True, zh='Amigos Wall', walk='约 10 分钟',
      sun='几条挂片线，难点多在最后三分之一转石板处；岩石还有些沙和碎，悠着点。',
      way='沿第一停车点主路下去，第一个岔口右转，下那段松散碎石的之字路；下到低处后往右顺主冲沟下行，中间要往下跳几次，墙在右手边，和 CarlyQuinn Crag 隔沟相对、高度差不多。'),
 dict(key='carlyquinn-crag', pull='p1', more=True, zh='CarlyQuinn Crag', walk='约 10 分钟',
      sun='专为新手领攀设计，挂片大多很密。',
      way='按 Classic Rock Wall 走，但经过它后继续沿主冲沟往东南走；再走两三分钟，右边出现更多岩体，左边有两块方方正正的黑色大石，岩壁就在它们左上方约 50–90 米的坡上。'),
 dict(key='tortuga-tower', pull='p1', more=True, zh='Tortuga Tower',
      sun='朝西南（朝公路），冬天大半天晒。四条线，岩石比看上去好。',
      way='按 Classic Rock Wall 走，穿过它的走廊后往正前方上面看，那道好看的岩棱就是；从走廊尽头爬上石堆到岩棱下，从 Classic Rock Wall 过去只要几分钟。'),
 dict(key='jessicas-wall', pull='p1', more=True, zh="Jessica's Wall", walk='15–20 分钟',
      sun='朝东南偏东，上午晒。线短，岩面是漂亮的黑色。',
      way='先到 Civilization Crag，从墙的南侧绕过去，朝一块平顶的大岩体走；迈一步踩上一块石头过到这块岩体（脚下是一条约 9 米的窄烟囱），从它下面明显的缝钻过去，出来后上方几分钟处是一条巨大的烟囱（The Chasm）；再翻过一条沟，下面就是 Jessica\'s Wall。'),
 dict(key='ghost-wall', pull='p1', more=True, zh='Ghost Wall',
      sun='第一停车点唯一一面白色砂岩墙，岩石不如周围结实。',
      way='按 Jessica\'s Wall 走，但最后不往下，直接横过去就到；在 Jessica\'s Wall 上方偏东、Dante\'s Wall 正下方。'),
 dict(key='meisters-edge', pull='p2', more=True, zh="Meister's Edge", walk='5 分钟以内',
      sun='朝东北，上午中段以后阴；招牌线 Meister\'s Edge 在棱左侧，下午中段前晒。',
      way='沿第二停车点主步道下去，第一个岔口右转，紧接着左转上一条攀岩者小路下到冲沟；沿冲沟上方的石板和土路走到那道明显的岩棱。'),
 dict(key='hackers-crag', pull='p2', more=True, zh='Hackers Crag', walk='5–10 分钟',
      sun='阴凉走廊，几乎任何时候都能找到阴面或阳面；左墙缓而易，右墙陡而难。',
      way='下到冲沟后像去 Black Corridor 一样往左（北）走，几乎马上就能在冲沟右侧（东）看到这条走廊，正对 Meister\'s Edge。爬上离冲沟约 6 米的一个缺口和小走廊，尽头穿过一些灌木就到走廊入口；右边的人行道一样的横台通往上层线路。'),
 dict(key='magic-bus', pull='p2', more=True, zh='Magic Bus',
      sun='停车场对面的一块巨石。',
      way='沿步道走到岔口右转，再走下一个左岔下到冲沟；往上游走约 45 米，转进右手第二条支沟，顺着走到顶，再沿石板往上；石板顶上右手边就是 Magic Bus。'),
 dict(key='arena', pull='p2', more=True, zh='The Arena',
      sun='朝东北，上午中段以后阴，通常招风。在 Magic Bus 背面的外倾面。',
      way='按 Magic Bus 走，经过它往右绕过拐角，再沿冲沟上到墙脚。从 California 12a 也能看到、走过去。'),
 dict(key='rescue-wall', pull='p2', more=True, zh='Rescue Wall',
      sun='朝东，下午全阴。三条 5.11+ 到 5.12- 的线，人少。',
      way='从停车场下到 Grand Circle 步道，往东朝第一停车点方向走几百米（刚过高处的 Magic Bus），左边有一条乱石沟；下去穿过冲沟再往上，沟越来越窄，直接把你带到墙脚。'),
 dict(key='california-12a', pull='p2', more=True, zh='California 12a',
      sun='Tsunami Wall 旁边的陡洞，岩面布满大洞。',
      way='按 Tsunami Wall 的走法，在冲沟里往西走，岩洞会出现在右手边。'),
 dict(key='uss-crag', pull='p2', more=True, zh='USS Crag', walk='15–20 分钟',
      sun='大部分季节全天晒。6 条 5.7–5.10d，都是快挂下降锚点，50 米绳够用，通常人少。',
      way='按 California 12a 走，经过它继续往前，在一块好看的大石处往上坡走。'),
 dict(key='guardian-angel-west', pull='p2', more=True, zh='Guardian Angel West',
      sun='连通第二停车点和 Calico Basin 的山口西侧的几处岩壁。',
      way='按 Black Corridor 走，就在进走廊之前向右（东）拐进那条明显的冲沟，有好走的小路。'),
 dict(key='sweet-pain-wall', pull='p2', more=True, zh='Sweet Pain Wall', walk='约 15 分钟',
      sun='下午阴，全年都舒服（夏天尤其）；不如 Black Corridor 挡风雨。外倾 5.11 为主，近年加了几条较容易的。',
      way='按 Black Corridor 走，过了那片光滑石板和水坑后往左（离开 Black Corridor 方向）；往左遇到的第一条沟，沟的左侧就是 Sweet Pain Wall。'),
 dict(key='hunter-s-thompson-dome', pull='p2', more=True, zh='Hunter S. Thompson Dome', walk='约 15 分钟',
      sun='右半边半腰有一道约 15 米宽的大屋檐，从停车场就能认出来。较高的“探险”墙，运动和传统都有，新线都是全挂片。',
      way='前段同 Sweet Pain：下到冲沟往左（北）约 30 米，往右上穿过水坑到一片长满灌木的沙地；从 Sweet Pain 的沟和墙脚往上爬，到墙脚顶上时右边（东）隔着大沟就能看到它。横过那条沟（往右下就是 Black Corridor 上层出口），到墙中间、大屋檐左边的墙脚。'),
 dict(key='pet-rock', pull='p2', more=True, zh='Pet Rock',
      sun='下午阴。短墙，四条运动线，陡、点多，岩石偏碎。',
      way='按 Hunter S. Thompson Dome 走，这面墙就在它正对面。'),
 dict(key='meetup-wall', pull='p2', more=True, zh='Meetup Wall',
      sun='线路都在朝西南的墙上，下午晒。全部有挂片和下降锚点。',
      way='经过 Sweet Pain，继续沿 Hunter S. Thompson Dome 左边的沟往上；刚过 Dome，右手边有一棵大松树，岩壁就在那里。顶上有一组铁链可以下降架顶绳。'),
 dict(key='gallery', pull='p2', more=True, zh='The Gallery',
      sun='朝南，冷天暖和。5.8 到 5.13，名线 The Gift（5.12d）在这里。',
      way='沿第二停车点步道走到岔口，走左边那条，上坡翻过小山到冲沟里一棵松树处，这里就在 Gallery 正下方；穿过冲沟顺石板上去就到。'),
 dict(key='wall-of-confusion', pull='p2', more=True, zh='Wall of Confusion',
      sun='晒、暖和。紧挨 Gallery，常接待那边的溢出人流，人多。',
      way='和 The Gallery 同一走法，到 Gallery 开始有线路的地方往左走。'),
 dict(key='battle-wall', pull='p2', more=True, zh='Battle Wall',
      sun='阳光多。缓坡为主，偶有陡鼓包，40 米绳加 8 把快挂够用。',
      way='在 Gallery 下面的沟里。从第二停车点下步道，在之字拐处走左边（Grand Circle Loop）翻过小山；在冲沟前两棵大枯树的第一棵处下到冲沟并穿过，往岩壁方向爬，找墙脚附近的一个缺口（去 Gallery 是在缺口前沿左侧横台走）。穿过缺口进沟，沿明显小路往西北约 30 米到第一批线路，其余也都在右手边。'),
 dict(key='observatory', pull='p2', more=True, zh='The Observatory',
      sun='可以看作 Gallery 往右（南）的延伸；右边宽缓的圆棱顶上有一个“独眼”大洞，从停车场能看到。单段和多段运动线都有。',
      way='按 Gallery 或 Stone Wall 走。上部主墙从右端 Bewitched 那条线附近上：绕过 Stone Wall 左边爬上一个大平台，再爬过 Bewitched 到一条斜台。底部走廊从左侧进：按 Gallery 走，穿过爬坡顶上的缺口下到沟里，往右进走廊。'),
 dict(key='calico-south-view-area', pull='p2', more=True, zh='Calico South View',
      sun='在 Observatory、Gallery 和 Wall of Confusion 上方，单段和多段运动线，墙脚大石多，认线要花点时间。',
      way='经过 Wall of Confusion 后往右上爬到 Stratocaster 那层台地的右端，有一块房子那么大的巨石，紧挨巨石后面的墙就是很多线路的起点。也可以爬完通到 Observatory 顶的线后，沿顶部往西北走，再朝那块巨石爬下去。'),
 dict(key='highland', pull='p2', more=True, zh='Highland',
      sun='朝西南偏西，上午阴、下午晒，适合凉天。浅棕和黑色竖条纹的墙，中间有一道朝右的大内角。进山远。',
      way='按 Sweet Pain、Meetup Wall 走，继续沿 Meetup 上方的沟往北上到 Middle Pass（能看到 Calico Basin 和拉斯维加斯大道）。西边那条底部有松树的陡窄沟不要上；继续保持岩壁在左手边往上，到下一条底部有松树的陡窄沟（沟底左下约 9 米的墙上有一条孤零零的挂片线，起步是一段约 2.5 米的陡石，旁边垒着石块），从这条沟上去。'),
 # ---- boulders (kind='boulder'): which problems are highlighted is decided in the page from the chosen V cap ----
 dict(key='sorange', pull='pk', kind='boulder', zh='Sorange', walk='约 8 分钟',
      sun='朝东南，上午有太阳。',
      way='最直接：从停车场西端（或中段）那条朝西北的小路走进 West Cluster。也可以走主路，在停车场和 The Cube 之间找一条向左（西）的岔路一直走。看到一面干净岩面上有一道很明显的镁粉痕迹、朝东南，就是 Sorange。'),
 dict(key='hound-dog', pull='pk', kind='boulder', zh='Hound Dog Arete', walk='约 9 分钟',
      sun='',
      way='先到 Main Area：从停车场东端走主路到 The Cube 前的路口右转（东），沿修好的步道走几分钟，左手有带路牌的岔路进石头堆。Hound Dog Arete 在 $600 Boulder 的下坡方向，是三块挨着的小石头。'),
 dict(key='potato-chip', pull='pk', kind='boulder', zh='Potato Chip', walk='约 8 分钟',
      sun='北面全天阴；背面晒到傍晚。',
      way='在 Main Area 中段、紧靠主路的一侧（石头堆的南缘）。石头不小，北面是半月形的悬面，沿口有一排薯片一样的薄片。'),
 dict(key='angel-dyno', pull='pk', kind='boulder', anchor='top', zh='Angel Dyno', walk='约 10 分钟',
      sun='线都在南面，一直晒到傍晚太阳落到山后。',
      way='在 Main Area 靠东的一头，是这片石头里最后几块之一，比 Bubble Butt Boulder 稍靠前。顶上是一块光滑的斜板，很好认。'),
 dict(key='prowler', pull='pk', kind='boulder', zh='Prowler', walk='约 10 分钟',
      sun='大半天都晒。',
      way='紧挨 Angel Dyno，在它左上方（西北）坡上一点。石头不大，一条船头一样的尖棱很显眼。'),
 dict(key='pearl', pull='pk', kind='boulder', anchor='top', zh='The Pearl', walk='约 10 分钟',
      sun='线主要在东北面（几乎不晒）和东南面（晒到下午三点左右）。',
      way='从停车场东北角的主路出发，先向北走一小段到 The Cube 前的东西向主路，右转（东），经过热身石头群继续走。The Pearl 就在路边左手，招牌线在光滑的东南面。'),
 dict(key='wave', pull='pk', kind='boulder', zh='The Wave', walk='约 11 分钟',
      sun='下午晒。',
      way='沿主路过了 The Pearl 再走一点，向左拐就是。石头不高。'),
 dict(key='monkey-bar', pull='pk', kind='boulder', anchor='right', zh='Monkey Bar', walk='约 20 分钟（约 1.3 公里，爬升 30 米）',
      sun='',
      way='从停车场东端沿主路向北朝 The Cube 走，快到时向右（东）转上 Kraft Mountain Loop Trail，一路经过左手边好几片石头，再走约 15 分钟。快到时小路分成两股，从石头两侧绕过。这是 Kraft 最有名的一块，天气好时基本都有人。'),
 dict(key='turtle-shell', pull='pr', kind='boulder', anchor='left', zh='Turtle Shell', walk='约 6 分钟',
      sun='整片 Red Spring 下午太阳转到山后就都阴了。',
      way='从停车场向左（西南）沿修好的步道走几分钟，上一小段坡，石头群在步道右手（西）的山坡上。Turtle Shell 是这一片靠东南端最大的那块，四面都有线，东面有几条洞顶线。'),
 dict(key='sundial', pull='pr', kind='boulder', anchor='right', zh='The Sundial', walk='约 6 分钟',
      sun='整片 Red Spring 下午太阳转到山后就都阴了。',
      way='和 Turtle Shell 同一片，在它西边十几米。上坡找一块像日晷的石头，正面是约 4 米高、带黑色岩漆的悬面。'),
 dict(key='cirque-du-soleil', pull='pr', kind='boulder', zh='Cirque Du Soleil', walk='约 10 分钟',
      sun='整片 Red Spring 下午太阳转到山后就都阴了。',
      way='从停车场走木栈道右侧（北边）那条踩得很实的小路，朝 Cannibal Crag 方向向北。看到 Tsunami Boulder（一条悬出来的棱很显眼）后离开小路，上石板约 15 米到它跟前，再顺着山坡直上约 90 米。Cirque Du Soleil 是一块独立的石头。'),
]

# ---------- grades ----------
def grade_num(g):
    """5.10d -> 10.75 ; returns None if unknown. Slash/plus grades take the harder end."""
    if not g: return None
    m = re.match(r'5\.(\d+)([a-d])?(?:/([a-d]))?([+-])?', g.strip())
    if not m: return None
    n = int(m.group(1)); letter = m.group(3) or m.group(2); pm = m.group(4)
    if n < 10:
        return n + (0.5 if pm == '+' else 0)
    if letter: sub = 'abcd'.index(letter)
    elif pm == '+': sub = 3
    elif pm == '-': sub = 0
    else: sub = 1
    return n + sub / 4
CAP = grade_num('5.10d')

def v_num(g):
    """V3 -> 3 ; ranges and +/- take the harder end (V4-5 -> 5, V5- -> 5) ; V-easy -> 0."""
    if not g: return None
    if re.match(r'V-?(easy|B)', g.strip(), re.I): return 0
    m = re.match(r'V(\d+)(?:-(\d+))?', g.strip())
    return int(m.group(2) or m.group(1)) if m else None

def classify(r):
    """Which tier a sport route gets is decided in the page from the chosen cap (app.js applyCap).
    Here: ns = why it never counts (trad, mixed, toprope, …), '' for a pure sport route."""
    t = (r.get('type') or '')
    kinds = [k.strip() for k in t.split(',')]
    is_sport = 'Sport' in kinds
    is_trad = 'Trad' in kinds
    is_tr = 'TR' in kinds
    pitches = 1
    m = re.search(r'(\d+) pitches', t)
    if m: pitches = int(m.group(1))
    if not is_sport or is_trad:
        ns = '传统攀' if is_trad and not is_sport else ('混合保护' if is_trad else ('顶绳' if is_tr else t.split(',')[0]))
    else: ns = ''
    return ns, pitches, grade_num(r.get('grade'))

def photo_list(url_or_id, kind):
    pat = 'route_%s_*' % url_or_id if kind == 'route' else 'area_%s*' % url_or_id
    out = []; seen = set()
    for fn in glob.glob(os.path.join(SRC, 'cache', pat)):
        h = open(fn).read()
        for m in re.finditer(r'assets/photos/climb/(\d+)_(?:medium|smallMed|large)_(\d+)\.jpg', h):
            if m.group(1) in seen: continue
            seen.add(m.group(1))
            cap = ''
            c = re.search(r'photo/%s/[^"]*"[^>]*>\s*(?:<img[^>]*alt="([^"]*)")?' % m.group(1), h)
            if c and c.group(1): cap = html.unescape(c.group(1))
            out.append({'u': 'https://mountainproject.com/assets/photos/climb/%s_medium_%s.jpg' % (m.group(1), m.group(2)), 'c': cap[:140]})
    return out

def feet(t):
    m = re.search(r'(\d+) ft', t or '')
    return int(m.group(1)) if m else None

def build_sector(a, kind):
    rs = []
    for r in a['routes']:
        if kind == 'boulder':   # tier is filled in by the page from the chosen cap
            ns, pitches, gn = '', 1, None
        else:
            ns, pitches, gn = classify(r)
        s = r['sections']
        rs.append({
            'id': r['id'], 'n': r['name'], 'g': r['grade'], 'gn': gn, 'vn': v_num(r['grade']) if kind == 'boulder' else None, 't': (r.get('type') or '').split(',')[0],
            'type': r.get('type'), 'ft': feet(r.get('type')), 'p': pitches,
            's': r.get('stars'), 'v': r.get('votes') or 0, 'tier': None, 'ns': ns,
            'desc': s.get('Description', ''), 'loc': s.get('Location', ''), 'pro': s.get('Protection', ''),
            'fa': r.get('fa') or '', 'url': r['url'],
            'ph': photo_list(r['id'], 'route')[:3],
        })
    return {'id': a['id'], 'name': a['name'], 'lat': a['lat'], 'lng': a['lng'],
            'desc': a['sections'].get('Description', ''), 'get': a['sections'].get('Getting There', ''),
            'url': 'https://www.mountainproject.com/area/%s' % a['id'],
            'ph': photo_list(a['id'], 'area')[:10], 'routes': rs}

def leaves(a):
    if a['routes']: yield a
    for c in a['children']:
        yield from leaves(c)

# ---------- trail graph ----------
def hav(a, b):
    R = 6371000; p1, p2 = math.radians(a[0]), math.radians(b[0])
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))

def graph(elements, kinds, oneway=False):
    G = {}; pos = {}
    for e in elements:
        if e['type'] != 'way' or e.get('tags', {}).get('highway') not in kinds: continue
        ns = e['nodes']; geo = e['geometry']
        ow = oneway and e['tags'].get('oneway') == 'yes'
        for i, n in enumerate(ns): pos[n] = (geo[i]['lat'], geo[i]['lon'])
        for i in range(len(ns) - 1):
            d = hav(pos[ns[i]], pos[ns[i + 1]])
            G.setdefault(ns[i], []).append((ns[i + 1], d))
            G.setdefault(ns[i + 1], [])
            if not ow: G[ns[i + 1]].append((ns[i], d))
    return G, pos

def nearest(pos, G, pt):
    return min((n for n in G), key=lambda n: hav(pos[n], pt))

def dijkstra(G, s):
    dist = {s: 0}; prev = {}; pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18): continue
        for v, w in G[u]:
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd; prev[v] = u; heapq.heappush(pq, (nd, v))
    return dist, prev

def path_to(prev, s, t):
    p = [t]
    while p[-1] != s: p.append(prev[p[-1]])
    return p[::-1]

FOOT = {'path', 'footway', 'steps', 'track', 'pedestrian', 'bridleway', 'service'}
TG, TP = graph(osm, FOOT)
foot_from = {}
for P in PULLS:
    s = nearest(TP, TG, (P['lat'], P['lng']))
    foot_from[P['key']] = (s,) + dijkstra(TG, s)

def approach(pull, target):
    """Best trail node: minimise trail distance + 3x off-trail distance to target."""
    s, dist, prev = foot_from[pull]
    best = min(dist, key=lambda n: dist[n] + 3 * hav(TP[n], target))
    nodes = path_to(prev, s, best)
    line = [[round(TP[n][1], 6), round(TP[n][0], 6)] for n in nodes]
    return {'trail': line, 'trail_m': round(dist[best]), 'off_m': round(hav(TP[best], target)),
            'off': [line[-1], [target[1], target[0]]]}

# ---------- assemble crags ----------
def walk_text(ap):
    """Walking time when the config gives none: ~55 m/min on trail, ~25 m/min off trail (sand, slabs, boulder hopping)."""
    m = ap['trail_m'] / 55 + ap['off_m'] / 25
    lo = max(3, int(round(m / 5.0)) * 5 if m >= 10 else int(round(m)))
    return '约 %d 分钟' % lo

# best-known crags: on the zoomed-out map they keep their name, the rest show as numbered dots
FAMOUS = {'panty-wall', 'civilization-crag', 'classic-rock-wall', 'cactus-massacre', 'dog-wall',
          'black-corridor', 'gallery', 'great-red-book', 'magic-bus',
          'monkey-bar', 'potato-chip', 'pearl', 'turtle-shell'}
out_crags = []
claimed = set()   # sub-areas already shown under another crag (The Rift contains Upper Rift)
for cfg in sorted(CRAGS, key=lambda c: c.get('more', False)):   # hand-picked crags claim their sub-areas first
    a = mp[cfg['key']]
    kind = cfg.get('kind', 'sport')
    if not glob.glob(os.path.join(SRC, 'cache', 'area_%s*' % a['id'])):
        raise SystemExit('data-src/cache 里没有 %s 的页面，照片会全部丢掉。先在 data-src 里跑 scrape.py（三组都跑）把页面抓回来再生成。' % cfg['key'])
    sectors = [build_sector(x, kind) for x in leaves(a) if x['id'] not in claimed]
    claimed.update(x['id'] for x in leaves(a))
    allr = [r for s in sectors for r in s['routes']]
    lat, lng = cfg.get('at', (a['lat'], a['lng']))
    ap = approach(cfg['pull'], (lat, lng))
    c = dict(cfg); c['kind'] = kind; c['famous'] = cfg['key'] in FAMOUS; c.pop('more', None); c.pop('at', None)
    c.setdefault('walk', walk_text(ap))
    c.update({'name': a['name'], 'lat': lat, 'lng': lng, 'url': 'https://www.mountainproject.com/area/%s' % a['id'],
              'desc': a['sections'].get('Description', ''), 'get': a['sections'].get('Getting There', ''),
              'ph': photo_list(a['id'], 'area')[:10], 'sectors': sectors, 'approach': ap})
    out_crags.append(c)
    ok = [r for r in allr if not r['ns'] and r['gn'] is not None and r['gn'] <= CAP]
    print('%-22s routes %3d sport<=10d %3d | trail %4dm + off %3dm | %s | photos %d' % (
        cfg['key'], len(allr), len(ok), ap['trail_m'], ap['off_m'], c['walk'], len(c['ph'])))
# numbering on the map and in the lists: per parking lot, nearest first
order = {p['key']: i for i, p in enumerate(PULLS)}
out_crags.sort(key=lambda c: (order[c['pull']], c['approach']['trail_m'] + c['approach']['off_m']))

# ---------- driving ----------
ROAD = {'primary', 'secondary', 'tertiary', 'unclassified', 'trunk', 'service', 'residential'}
seen = set(); merged = []
for e in roads + osm:
    if e['type'] == 'way' and e['id'] not in seen:
        seen.add(e['id']); merged.append(e)
RG, RP = graph(merged, ROAD, oneway=True)
loop = [e for e in merged if e.get('tags', {}).get('name') in ('Scenic Loop Drive', 'Red Rock Scenic Drive')]
# entrance = junction of the scenic drive with SR-159 (Red Rock Canyon Road)
hw = set(n for e in merged if e.get('tags', {}).get('name') == 'Red Rock Canyon Road' for n in e['nodes'])
# start on the highway ~1.5 km east (town side) of the entrance turn
ent_nodes = [n for e in loop for n in e['nodes'] if n in hw]
print('loop/highway junction nodes', [(RP[n]) for n in ent_nodes])

def drive(a, b):
    s = nearest(RP, RG, a); t = nearest(RP, RG, b)
    dist, prev = dijkstra(RG, s)
    if t not in dist: return None
    return [[round(RP[n][1], 6), round(RP[n][0], 6)] for n in path_to(prev, s, t)], round(dist[t])

FEE = (36.1352, -115.4276)   # refined below from data print
drv = {}
if ent_nodes:
    ent = min(ent_nodes, key=lambda n: hav(RP[n], (P1['lat'], P1['lng'])))
    E = RP[ent]
    for k, a, b in (('in1', E, (P1['lat'], P1['lng'])), ('in2', (P1['lat'], P1['lng']), (P2['lat'], P2['lng']))):
        r = drive(a, b); drv[k] = {'line': r[0], 'm': r[1]} if r else None
        print(k, r and r[1])
    # full remaining loop from P2 back to the highway
    exits = [n for n in ent_nodes if n != ent] or ent_nodes
    best = None
    for n in exits:
        r = drive((P2['lat'], P2['lng']), RP[n])
        if r and (best is None or r[1] < best[1]): best = r
    drv['out'] = {'line': best[0], 'm': best[1]} if best else None
    print('out', best and best[1])
    drv['entrance'] = [E[1], E[0]]
# Calico Basin: turn off SR-159 onto Calico Basin Road, then to the two lots
cb = set(n for e in merged if e.get('tags', {}).get('name') == 'Calico Basin Road' for n in e['nodes']) & hw
print('calico basin junction', [RP[n] for n in cb])
if cb:
    J = RP[next(iter(cb))]
    drv['junction'] = [J[1], J[0]]
    for k, P in (('cbr', PR), ('cbk', PK)):
        r = drive(J, (P['lat'], P['lng'])); drv[k] = {'line': r[0], 'm': r[1]} if r else None
        print(k, r and r[1], r and hav((r[0][-1][1], r[0][-1][0]), (P['lat'], P['lng'])))

# ---------- overlays ----------
def feats(elements, pred, props):
    fs = []
    for e in elements:
        if e['type'] == 'way' and pred(e.get('tags', {})):
            fs.append({'type': 'Feature', 'properties': props(e['tags']),
                       'geometry': {'type': 'LineString', 'coordinates': [[round(p['lon'], 6), round(p['lat'], 6)] for p in e['geometry']]}})
    return {'type': 'FeatureCollection', 'features': fs}
trails = feats(osm, lambda t: t.get('highway') in ('path', 'footway', 'steps', 'track', 'bridleway'), lambda t: {'name': t.get('name', '')})
roadfc = feats(merged, lambda t: t.get('highway') in ROAD, lambda t: {'name': t.get('name', ''), 'loop': t.get('name') in ('Scenic Loop Drive', 'Red Rock Scenic Drive'), 'ow': t.get('oneway') == 'yes'})

# other named crags from OSM as faint landmarks
marks = []
mine = [(c['lat'], c['lng']) for c in out_crags]
for e in osm:
    t = e.get('tags', {})
    if t.get('climbing') == 'crag' and t.get('name'):
        if e['type'] == 'node': p = (e['lat'], e['lon'])
        elif e.get('bounds'): b = e['bounds']; p = ((b['minlat'] + b['maxlat']) / 2, (b['minlon'] + b['maxlon']) / 2)
        else: continue
        if min(hav(p, m) for m in mine) > 35: marks.append({'n': t['name'], 'lat': round(p[0], 6), 'lng': round(p[1], 6)})
for e in osm:
    t = e.get('tags', {})
    if e['type'] == 'node' and t.get('amenity') == 'toilets':
        marks.append({'n': '厕所', 'lat': e['lat'], 'lng': e['lon'], 'k': 'wc'})

data = {'built': __import__('datetime').date.today().isoformat(), 'pullouts': PULLS, 'crags': out_crags,
        'drive': drv, 'trails': trails, 'roads': roadfc, 'marks': marks}
js = 'window.DATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';'
open(os.path.join(ROOT, 'src', 'data.js'), 'w').write(js)
print('data.js', len(js) // 1024, 'KB', 'trails', len(trails['features']), 'roads', len(roadfc['features']), 'marks', len(marks))
subprocess.run(['node', os.path.join(ROOT, 'scripts', 'build-shell.mjs')], check=True)
