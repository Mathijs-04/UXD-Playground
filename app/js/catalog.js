// Every sound in Audio/, with the tags the director uses to decide what plays.
// Paths are relative to Audio/. Tag meanings are in docs/ENGINE-V2.md.

export const TIMES = ['dawn', 'day', 'dusk', 'night'];
export const WEATHERS = ['clear', 'fog', 'rain', 'storm', 'snow'];
const ALL = TIMES;
const DAY = ['dawn', 'day'];
const DAYLIGHT = ['dawn', 'day', 'dusk'];
const DARK = ['dusk', 'night'];

// ---------------------------------------------------------------- loops
// time: when it fits. threat / eerie (0-1): how dangerous / unnatural it sounds.
// wildlife (0-1): how much animal life is in it (turned down by that share during a hush).
// inside: recorded indoors. weather: a base loop that only plays in that weather (and then is preferred).
// space: overrides the location's inside space while this loop is the base.
// trimDb: makes up for files left quieter than -23 LUFS (see Audio/README.md).
const L = (file, time, threat, eerie, wildlife, more = {}) => ({ file: `loops/${file}.ogg`, time, threat, eerie, wildlife, inside: false, ...more });

export const LOOPS = {
  // forests
  'forest-day':       L('forests-woodlands/forest-day', DAY, 0.05, 0.0, 0.9),
  'forest-clearing':  L('forests-woodlands/forest-clearing', DAY, 0.1, 0.0, 0.8),
  'forest-pine':      L('forests-woodlands/forest-pine', DAYLIGHT, 0.2, 0.1, 0.5),
  'forest-autumn':    L('forests-woodlands/forest-autumn', ['day', 'dusk'], 0.25, 0.1, 0.5),
  'rainforest':       L('forests-woodlands/rainforest', DAYLIGHT, 0.25, 0.15, 0.9),
  'forest-enchanted': L('forests-woodlands/forest-enchanted', ['day', 'dusk', 'night'], 0.2, 0.7, 0.5),
  'forest-night':     L('forests-woodlands/forest-night', DARK, 0.45, 0.2, 0.7),
  'forest-spooky':    L('forests-woodlands/forest-spooky', DARK, 0.75, 0.85, 0.3),
  // wetlands
  'lake':             L('wetlands-swamps/lake', DAY, 0.05, 0.0, 0.6),
  'swamp':            L('wetlands-swamps/swamp', ['day', 'dusk', 'night'], 0.5, 0.4, 0.6),
  'marsh-night':      L('wetlands-swamps/marsh-night', DARK, 0.3, 0.2, 0.8),
  // plains
  'meadow':           L('plains-farmlands/meadow', DAY, 0.05, 0.0, 0.9),
  'farmyard':         L('plains-farmlands/farmyard', DAY, 0.0, 0.0, 0.6),
  'summer-evening':   L('plains-farmlands/summer-evening', DARK, 0.1, 0.0, 0.8),
  // mountains
  'mountain-peak':    L('mountains-highlands/mountain-peak', DAYLIGHT, 0.2, 0.0, 0.1),
  'winter-wind':      L('mountains-highlands/winter-wind', ALL, 0.5, 0.3, 0.0),
  'strong-wind':      L('mountains-highlands/strong-wind', ALL, 0.6, 0.3, 0.0),
  'blizzard':         L('mountains-highlands/blizzard', ALL, 0.5, 0.2, 0.0, { weather: ['snow'] }),
  // deserts
  'desert-wind':      L('deserts-wastelands/desert-wind', ALL, 0.3, 0.1, 0.0),
  'wasteland':        L('deserts-wastelands/wasteland', ALL, 0.55, 0.4, 0.0),
  // coasts
  'waves-1':          L('coasts-oceans/waves-1', ALL, 0.3, 0.0, 0.0),
  'waves-2':          L('coasts-oceans/waves-2', ALL, 0.25, 0.0, 0.0),
  'waves-3':          L('coasts-oceans/waves-3', ALL, 0.15, 0.0, 0.0),
  'waves-4':          L('coasts-oceans/waves-4', ALL, 0.35, 0.0, 0.0),
  'stormy-sea':       L('coasts-oceans/stormy-sea', ALL, 0.6, 0.2, 0.0, { weather: ['storm'] }),
  'underwater-hum':   L('coasts-oceans/underwater-hum', ALL, 0.5, 0.7, 0.0),
  // towns
  'village':          L('towns-cities/village', DAY, 0.05, 0.0, 0.3),
  'city':             L('towns-cities/city', ['day'], 0.1, 0.0, 0.1),
  'town-evening':     L('towns-cities/town-evening', DARK, 0.3, 0.1, 0.1),
  // taverns and castles
  'tavern':           L('taverns-castles/tavern', ['day', 'dusk', 'night'], 0.1, 0.0, 0.0, { inside: true }),
  'tavern-quiet':     L('taverns-castles/tavern-quiet', ALL, 0.05, 0.0, 0.0, { inside: true, trimDb: 2 }),
  'castle-corridors': L('taverns-castles/castle-corridors', ALL, 0.4, 0.3, 0.0, { inside: true, space: 'hall', trimDb: 3 }),
  // campsites
  'campfire':         L('campsites-wilderness/campfire', ALL, 0.05, 0.0, 0.0, { trimDb: 5 }),
  'bonfire':          L('campsites-wilderness/bonfire', ALL, 0.15, 0.0, 0.0),
  'embers':           L('campsites-wilderness/embers', ALL, 0.4, 0.15, 0.0, { trimDb: 3 }),
  // underground
  'cellar-drip':      L('underground-dungeons/cellar-drip', ALL, 0.35, 0.2, 0.0, { inside: true, trimDb: 2 }),
  'underground-river':L('underground-dungeons/underground-river', ALL, 0.4, 0.3, 0.0, { inside: true }),
  'dungeon':          L('underground-dungeons/dungeon', ALL, 0.6, 0.5, 0.0, { inside: true }),
  'cavern':           L('underground-dungeons/cavern', ALL, 0.75, 0.7, 0.0, { inside: true }),
  // shared layers
  'torch':            L('layers/fire/torch', ALL, 0.3, 0.1, 0.0, { inside: true, trimDb: 3 }),
  'stream':           L('layers/water/stream', ALL, 0.1, 0.0, 0.0),
  'waterfall':        L('layers/water/waterfall', DAYLIGHT, 0.1, 0.0, 0.0),
  'crickets':         L('layers/nature/crickets', DARK, 0.1, 0.0, 1.0),
  'dark-drone':       L('layers/eerie/dark-drone', ALL, 0.5, 1.0, 0.0),
  'fog':              L('layers/weather/fog', ALL, 0.3, 0.4, 0.0),
  'morning-mist':     L('layers/weather/morning-mist', ALL, 0.1, 0.1, 0.0),
  'light-rain':       L('layers/weather/light-rain', ALL, 0.1, 0.0, 0.0),
  'rain-on-roof':     L('layers/weather/rain-on-roof', ALL, 0.05, 0.0, 0.0, { inside: true }),
  'thunderstorm':     L('layers/weather/thunderstorm', ALL, 0.5, 0.1, 0.0),
};

// What each weather adds. Inside, rain is heard on the roof and a storm adds that too (the storm itself is muffled).
export const WEATHER = {
  clear: { label: 'Clear', layers: {} },
  fog:   { label: 'Fog',   layers: { dawn: ['morning-mist'], day: ['morning-mist'], dusk: ['fog'], night: ['fog'] }, gainDb: -4 },
  rain:  { label: 'Rain',  layers: { all: ['light-rain'] }, inside: { all: ['rain-on-roof'] }, gainDb: -2 },
  storm: { label: 'Storm', layers: { all: ['thunderstorm'] }, inside: { all: ['rain-on-roof', 'thunderstorm'] }, gainDb: 0 },
  snow:  { label: 'Snow',  layers: { all: ['blizzard'] }, gainDb: -3 },
};

// ---------------------------------------------------------------- one-shots
// kind: wildlife (paused and turned down in a hush), monster (Threat sets how often and how close), nature
// (rustles, twigs, rockfall: more of them as Threat rises), eerie (Eeriness), weather, people.
// where: 'out' (an outdoor sound, muffled when inside), 'in' (only when inside), 'any'.
// threat / eerie: how scary or unnatural. dist: closest and furthest it may sound (0 = right here, 1 = far).
// w: how often compared with others of its kind. gap: seconds before the same group may play again.
// timeW: weight per time of day. fixedPan: the file already moves, so it isn't panned.
const S = (files, kind, loc, more = {}) => ({
  files: files.map(f => `oneshots/${f}.ogg`), kind, loc, time: ALL, where: 'out', threat: 0, eerie: 0,
  dist: [0.2, 1], w: 1, gap: 25, ...more,
});
const DRY = ['clear', 'fog'];
const OUTDOOR = ['forest', 'wetlands', 'plains', 'mountains', 'desert', 'coast', 'town', 'camp'];
const WILD = ['forest', 'wetlands', 'plains', 'mountains', 'desert', 'camp'];

export const SHOTS = {
  // wildlife
  'songbird':   S(['birds/songbird-song', 'birds/songbird-chirps', 'birds/bird-chirp'], 'wildlife', ['forest', 'plains', 'camp', 'town', 'wetlands'], { time: DAY, weather: DRY, w: 1.4, timeW: { dawn: 2 } }),
  'woodpecker': S(['birds/woodpecker-drum'], 'wildlife', ['forest', 'camp'], { time: DAY, weather: DRY, w: 0.6, dist: [0.3, 1] }),
  'quail':      S(['birds/quail-call'], 'wildlife', ['plains', 'forest', 'camp'], { time: DAY, weather: DRY, w: 0.6 }),
  'peacock':    S(['birds/peacock-call'], 'wildlife', ['forest', 'plains'], { time: ['day'], weather: DRY, w: 0.25, gap: 120 }),
  'killdeer':   S(['birds/killdeer-call'], 'wildlife', ['wetlands', 'plains', 'coast'], { time: DAY, weather: DRY, w: 0.6 }),
  'hawk':       S(['birds/hawk-cry-1', 'birds/hawk-cry-2'], 'wildlife', ['mountains', 'plains', 'desert', 'forest'], { time: ['day'], w: 0.6, dist: [0.4, 1] }),
  'raven':      S(['birds/raven-caw'], 'wildlife', ['forest', 'wetlands', 'mountains', 'desert', 'town', 'plains', 'camp'], { time: DAYLIGHT, eerie: 0.2, w: 0.6 }),
  'owl':        S(['birds/owl-hoot'], 'wildlife', ['forest', 'wetlands', 'camp', 'plains', 'town'], { time: DARK, eerie: 0.15, w: 1, timeW: { night: 1.5 } }),
  'seagull':    S([1, 2, 3, 4, 5, 6, 7].map(i => `birds/seagull-call-${i}`), 'wildlife', ['coast'], { time: DAYLIGHT, w: 1.6, gap: 6 }),
  'rooster':    S(['birds/rooster-crow'], 'wildlife', ['plains', 'town'], { time: DAY, w: 0.6, timeW: { dawn: 3, day: 0.3 }, gap: 90, dist: [0.3, 1] }),
  'cow':        S(['animals/cow-moo', 'animals/cow-herd'], 'wildlife', ['plains'], { time: DAYLIGHT, w: 0.8, dist: [0.3, 1] }),
  'sheep':      S(['animals/sheep-bleat'], 'wildlife', ['plains', 'mountains'], { time: DAYLIGHT, w: 0.7, dist: [0.3, 1] }),
  'horse':      S(['animals/horse-neigh'], 'wildlife', ['plains', 'town', 'camp'], { w: 0.5 }),
  'dog':        S(['animals/dog-bark', 'animals/dog-bark-2'], 'wildlife', ['town', 'plains', 'camp'], { w: 0.6, dist: [0.3, 1] }),
  'dog-howl':   S(['animals/dog-howl'], 'wildlife', ['town', 'plains'], { time: DARK, w: 0.3, dist: [0.5, 1], gap: 90 }),
  'cat':        S(['animals/cat-meow'], 'wildlife', ['town', 'tavern'], { where: 'any', w: 0.4, dist: [0.1, 0.7] }),
  'frog':       S(['animals/frog-croak'], 'wildlife', ['wetlands', 'forest', 'camp'], { time: DARK, w: 1.2, timeW: { night: 1.3 } }),
  'flies':      S(['animals/flies-buzz'], 'wildlife', ['wetlands', 'desert', 'underground'], { time: ['day', 'dusk'], threat: 0.2, w: 0.4, dist: [0.1, 0.5] }),
  'bat':        S(['animals/bat-screech'], 'wildlife', ['underground', 'forest', 'camp', 'mountains'], { time: DARK, eerie: 0.3, w: 0.7 }),
  'rat':        S(['animals/rat-squeak-1', 'animals/rat-squeak-2'], 'wildlife', ['underground', 'town', 'tavern'], { where: 'any', w: 0.6, dist: [0.1, 0.6] }),
  'snake':      S(['animals/snake-rattle'], 'wildlife', ['desert', 'wetlands'], { time: ['day', 'dusk'], threat: 0.2, w: 0.4, dist: [0.1, 0.6] }),
  'whale':      S(['animals/whale-song'], 'wildlife', ['coast'], { eerie: 0.2, w: 0.3, dist: [0.5, 1], gap: 120 }),
  // monsters
  'wolf-distant': S(['animals/wolf-howl-distant'], 'monster', ['forest', 'mountains', 'camp', 'plains'], { time: DARK, threat: 0.15, w: 0.5, dist: [0.8, 1], gap: 60 }),
  'wolf-howl':    S(['animals/wolf-howl', 'animals/wolf-howl-2', 'animals/wolf-howl-3'], 'monster', ['forest', 'mountains', 'camp', 'plains', 'wetlands'], { time: DARK, threat: 0.3, w: 1.2, dist: [0.2, 1], gap: 40 }),
  'wolf-pack':    S(['animals/wolf-pack-howl'], 'monster', ['forest', 'mountains', 'camp', 'plains'], { time: DARK, threat: 0.45, w: 0.7, dist: [0.3, 1], gap: 90 }),
  'beast-growl':  S(['creatures/beast-growl', 'creatures/beast-growl-2'], 'monster', ['forest', 'camp', 'underground', 'desert', 'mountains', 'wetlands'], { threat: 0.5, w: 1, dist: [0, 1] }),
  'snarl-close':  S(['creatures/snarl-close'], 'monster', [...WILD, 'underground'], { threat: 0.7, w: 0.6, dist: [0, 0.3], gap: 60 }),
  'heavy-steps':  S(['creatures/footsteps-heavy'], 'monster', ['forest', 'mountains', 'underground', 'camp'], { threat: 0.55, w: 0.6, dist: [0.1, 0.7], gap: 60 }),
  'giant-spider': S(['creatures/giant-spider', 'creatures/giant-spider-walk'], 'monster', ['forest', 'underground', 'wetlands', 'camp'], { threat: 0.55, eerie: 0.2, w: 0.8, dist: [0.1, 0.8] }),
  'goblin':       S(['creatures/goblin-death'], 'monster', ['forest', 'camp', 'underground', 'mountains'], { threat: 0.35, w: 0.4, dist: [0.4, 1], gap: 90 }),
  'wings':        S(['creatures/wings-flap'], 'monster', ['mountains', 'coast', 'desert', 'forest', 'plains'], { threat: 0.6, w: 0.5, dist: [0.2, 0.9], gap: 90 }),
  'dragon':       S(['creatures/dragon-roar'], 'monster', ['mountains', 'forest', 'desert', 'plains', 'underground'], { threat: 0.85, w: 0.5, dist: [0.3, 1], gap: 180, noPitch: true }),
  'sea-dragon':   S(['creatures/sea-dragon-roar'], 'monster', ['coast'], { threat: 0.85, w: 0.6, dist: [0.4, 1], gap: 180, noPitch: true }),
  // nature: signs that something is moving out there
  'twig':       S(['nature/twig-snap'], 'nature', ['forest', 'camp'], { threat: 0.3, dist: [0.1, 0.6] }),
  'rustle':     S(['nature/rustle-leaves', 'nature/rustle-branches', 'nature/rustle-grass'], 'nature', ['forest', 'camp', 'plains', 'wetlands'], { threat: 0.25, dist: [0.1, 0.6] }),
  'rockfall':   S(['nature/rockfall'], 'nature', ['mountains', 'underground'], { threat: 0.2, w: 0.6, dist: [0.3, 1], gap: 60 }),
  'bog':        S(['water/bog-bubbles'], 'nature', ['wetlands'], { w: 1, dist: [0.1, 0.7] }),
  'shore':      S(['water/shore-waves'], 'nature', ['coast'], { w: 0.3, dist: [0.3, 0.8], gap: 90 }),
  'wave-crash': S([1, 2, 3, 4].map(i => `water/wave-crash-${i}`), 'nature', ['coast'], { w: 1.2, dist: [0.3, 1], gap: 8 }),
  'splash':     S(['water/splash'], 'nature', ['wetlands', 'coast', 'underground'], { w: 0.5, dist: [0.2, 0.9] }),
  // weather
  'wind-gust':      S(['weather/wind-gust'], 'weather', ['mountains', 'desert', 'coast', 'plains'], { w: 1, dist: [0.2, 0.8], gap: 15 }),
  'snow-gust':      S(['weather/wind-gust'], 'weather', OUTDOOR, { weather: ['snow'], w: 1, dist: [0.2, 0.8], gap: 15 }),
  'thunder-far':    S(['weather/thunder-distant'], 'weather', [...OUTDOOR, 'tavern'], { weather: ['storm'], w: 0.8, dist: [0.7, 1], gap: 40, flash: true }),
  'thunder-close':  S(['weather/thunder-close', 'weather/thunder-close-2'], 'weather', [...OUTDOOR, 'tavern'], { weather: ['storm'], w: 1, dist: [0.1, 0.5], gap: 20, noPitch: true, flash: true }),
  // eerie
  'haunting-wind':  S(['weather/wind-haunting', 'weather/wind-haunting-2'], 'eerie', ['mountains', 'desert', 'underground', 'forest', 'wetlands'], { where: 'any', eerie: 0.45, dist: [0.3, 1], gap: 60 }),
  'ghostly-tone':   S(['spooky/ghostly-tone'], 'eerie', [...OUTDOOR, 'tavern', 'underground'], { where: 'any', eerie: 0.45, dist: [0.2, 0.9] }),
  'ghost-whisper':  S(['spooky/ghost-whisper'], 'eerie', ['underground', 'forest', 'wetlands', 'tavern'], { where: 'any', eerie: 0.6, dist: [0.05, 0.5], gap: 60 }),
  'ghost-creepy':   S(['spooky/ghost-creepy'], 'eerie', ['underground', 'forest', 'wetlands', 'tavern'], { where: 'any', eerie: 0.7, dist: [0.2, 0.9], gap: 60 }),
  'ghost-wail':     S(['spooky/ghost-wail'], 'eerie', ['underground', 'forest', 'wetlands', 'tavern', 'town'], { where: 'any', eerie: 0.8, dist: [0.4, 1], gap: 90 }),
  'deep-sea':       S(['spooky/deep-sea-alien'], 'eerie', ['coast', 'underground'], { eerie: 0.8, dist: [0.5, 1], gap: 90 }),
  'whale-eerie':    S(['animals/whale-song-2', 'animals/whale-song-3'], 'eerie', ['coast'], { eerie: 0.5, dist: [0.5, 1], gap: 90 }),
  'steps-distant':  S(['spooky/footsteps-distant'], 'eerie', ['underground', 'tavern', 'town', 'forest'], { where: 'any', threat: 0.4, eerie: 0.5, dist: [0.5, 1], gap: 120 }),
  'chains':         S(['spooky/chains-drag'], 'eerie', ['underground', 'tavern'], { where: 'in', threat: 0.4, eerie: 0.5, dist: [0.3, 1], gap: 60 }),
  // people, buildings
  'church-bell':  S(['objects/church-bell'], 'people', ['town', 'plains'], { time: DAYLIGHT, w: 0.5, dist: [0.5, 1], gap: 300, noPitch: true }),
  'door-wood':    S(['objects/door-wood-creak'], 'people', ['town', 'tavern'], { where: 'any', w: 0.7, dist: [0.1, 0.8] }),
  'door-heavy':   S(['objects/door-heavy'], 'people', ['tavern', 'underground', 'town'], { where: 'any', w: 0.5, dist: [0.2, 0.9], gap: 45 }),
  'door-knock':   S(['objects/door-knock'], 'people', ['town', 'tavern'], { where: 'any', w: 0.3, dist: [0.1, 0.7], gap: 90 }),
  'blacksmith':   S(['people/blacksmith-hammer'], 'people', ['town'], { time: DAYLIGHT, w: 0.5, dist: [0.3, 1], gap: 120 }),
  'guard':        S(['people/footsteps-guard'], 'people', ['town', 'tavern', 'underground'], { where: 'any', w: 0.6, dist: [0.2, 0.9], gap: 45 }),
  'snow-steps':   S(['people/footsteps-snow'], 'people', ['mountains', 'forest', 'plains', 'town', 'camp'], { weather: ['snow'], w: 0.6, dist: [0.2, 0.8], gap: 60 }),
  'cart':         S(['people/horse-cart'], 'people', ['town', 'plains'], { time: DAYLIGHT, w: 0.5, dist: [0.3, 1], gap: 120 }),
  'gallop':       S(['animals/horse-gallop'], 'people', ['plains', 'town', 'forest', 'camp'], { w: 0.3, dist: [0.2, 0.8], gap: 150, fixedPan: true, noPitch: true }),
  'floorboard':   S(['spooky/floorboard-creak', 'spooky/floorboard-creak-2'], 'people', [...OUTDOOR, 'tavern'], { where: 'in', eerie: 0.2, w: 0.8, dist: [0.1, 0.6] }),
  'creak':        S(['spooky/creak-heavy', 'spooky/creak-wood-heavy'], 'people', [...OUTDOOR, 'tavern', 'underground'], { where: 'in', eerie: 0.3, w: 0.5, dist: [0.1, 0.8] }),
};

// ---------------------------------------------------------------- locations
// base: main loops. extras: optional layers (extraChance: how often one plays). space: acoustic space outside and
// inside. rates: one-shots per minute at Activity 1 (monster and eerie rates come from Threat and Eeriness).
// indoor: the location itself is inside. timeless: time of day doesn't matter (underground).
export const LOCATIONS = {
  forest: {
    label: 'Forests & Woodlands', weathers: WEATHERS, space: { out: 'forest', in: 'room' }, crickets: true,
    base: ['forest-day', 'forest-clearing', 'forest-pine', 'forest-autumn', 'rainforest', 'forest-enchanted', 'forest-night', 'forest-spooky'],
    extras: ['stream', 'waterfall'], extraChance: 0.4,
    rates: { wildlife: 3, nature: 0.6, people: 0.1, weather: 0.2 },
  },
  wetlands: {
    label: 'Wetlands & Swamps', weathers: ['clear', 'fog', 'rain', 'storm'], space: { out: 'marsh', in: 'room' }, crickets: true,
    base: ['lake', 'swamp', 'marsh-night'], extras: [], extraChance: 0,
    rates: { wildlife: 3, nature: 0.8, people: 0, weather: 0.2 },
  },
  plains: {
    label: 'Plains & Farmlands', weathers: WEATHERS, space: { out: 'open', in: 'room' }, crickets: true,
    base: ['meadow', 'farmyard', 'summer-evening'], extras: ['stream'], extraChance: 0.3,
    rates: { wildlife: 2.5, nature: 0.5, people: 0.6, weather: 0.3 },
  },
  mountains: {
    label: 'Mountains & Highlands', weathers: WEATHERS, space: { out: 'valley', in: 'room' },
    base: ['mountain-peak', 'winter-wind', 'blizzard'], extras: ['stream', 'waterfall', 'strong-wind'], extraChance: 0.4,
    rates: { wildlife: 1, nature: 0.5, people: 0.1, weather: 0.8 },
  },
  desert: {
    label: 'Deserts & Wastelands', weathers: ['clear', 'storm'], weatherLayers: { storm: ['strong-wind'] },
    space: { out: 'open', in: 'room' }, crickets: true,
    base: ['desert-wind'], extras: ['wasteland'], extraChance: 1,
    rates: { wildlife: 0.6, nature: 0.4, people: 0, weather: 0.6 },
  },
  coast: {
    label: 'Coasts & Oceans', weathers: ['clear', 'fog', 'rain', 'storm'], weatherLayers: { storm: [] },
    space: { out: 'open', in: 'room' },
    base: ['waves-1', 'waves-2', 'waves-3', 'waves-4', 'stormy-sea'], extras: ['underwater-hum'], extraChance: 0.6,
    rates: { wildlife: 3, nature: 1.5, people: 0, weather: 0.4 },
  },
  town: {
    label: 'Towns & Cities', weathers: WEATHERS, space: { out: 'street', in: 'room' },
    base: ['village', 'city', 'town-evening'], extras: [], extraChance: 0,
    rates: { wildlife: 1.5, nature: 0.1, people: 2, weather: 0.2 },
  },
  tavern: {
    label: 'Taverns & Castles', weathers: ['clear', 'rain', 'storm', 'snow'], space: { out: 'street', in: 'room' }, indoor: true,
    base: ['tavern', 'tavern-quiet', 'castle-corridors'], extras: ['torch'], extraChance: 0.3,
    rates: { wildlife: 0.4, nature: 0, people: 2, weather: 0 },
  },
  camp: {
    label: 'Campsites & Wilderness', weathers: WEATHERS, space: { out: 'forest', in: 'room' }, crickets: true,
    base: ['campfire', 'bonfire', 'embers'],
    extras: ['forest-clearing', 'forest-pine', 'meadow', 'summer-evening', 'forest-night', 'forest-spooky'], extraChance: 1, extraGainDb: -6,
    rates: { wildlife: 2, nature: 0.6, people: 0.3, weather: 0.2 },
  },
  underground: {
    label: 'Underground & Dungeons', weathers: ['clear'], space: { out: 'open', in: 'cave' }, indoor: true, timeless: true,
    base: ['dungeon', 'cavern', 'cellar-drip', 'underground-river'], extras: ['torch', 'cellar-drip', 'underground-river'], extraChance: 0.5,
    rates: { wildlife: 1, nature: 0.6, people: 0.4, weather: 0 },
  },
};
