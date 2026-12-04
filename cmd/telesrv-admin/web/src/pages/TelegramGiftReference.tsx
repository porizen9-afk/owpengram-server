// Reference metadata only. Adapted from Gift Club (2026), Telegram Gifts and Stars Dataset,
// CC BY 4.0: https://github.com/gift-club/telegram-gifts-dataset/tree/main/data
// Source fields retained: name, identifier, snapshot date. Artwork, prices and market fields omitted.
// No network requests or automatic publication of gifts.
import { useMemo, useState } from "react";
import { QueryPanel } from "../components/ui";

type Kind = "collection" | "limited" | "regular";
type Entry = { kind: Kind; name: string; id: string; date: string };
const entries: Entry[] = [
  {
    "kind": "limited",
    "name": "Algorithm Cup",
    "id": "6050827940390765935",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Algorithm Cups",
    "id": "algorithmcup",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Artisan Brick",
    "id": "6005797617768858105",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Artisan Bricks",
    "id": "artisanbrick",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Astral Shard",
    "id": "5933629604416717361",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Astral Shards",
    "id": "astralshard",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "B-Day Candle",
    "id": "5782984811920491178",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "B-Day Candles",
    "id": "bdaycandle",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Berry Box",
    "id": "5882252952218894938",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Berry Boxes",
    "id": "berrybox",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Big Year",
    "id": "6028283532500009446",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Big Years",
    "id": "bigyear",
    "date": "2026-11-08"
  },
  {
    "kind": "regular",
    "name": "Birthday Cake",
    "id": "5170144170496491616",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Black Briefcase",
    "id": "5884080014126745057",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Black Compression Shirt",
    "id": "6001425315291727333",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Black Sneakers",
    "id": "6001229799790478558",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Bling Binkies",
    "id": "blingbinky",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Bling Binky",
    "id": "5902339509239940491",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Bonded Ring",
    "id": "5870661333703197240",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Bonded Rings",
    "id": "bondedring",
    "date": "2026-11-08"
  },
  {
    "kind": "regular",
    "name": "Bouquet of Flowers",
    "id": "5170314324215857265",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Bow Tie",
    "id": "5895544372761461960",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Bow Ties",
    "id": "bowtie",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Builder Bear",
    "id": "6026193266406327981",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Bunny Muffin",
    "id": "5935936766358847989",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Bunny Muffins",
    "id": "bunnymuffin",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Candy Cane",
    "id": "6003373314888696650",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Candy Canes",
    "id": "candycane",
    "date": "2026-11-08"
  },
  {
    "kind": "regular",
    "name": "Champagne Bottle",
    "id": "6028601630662853006",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Chill Flame",
    "id": "5999277561060787166",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Chill Flames",
    "id": "chillflame",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Christmas Tree",
    "id": "5922558454332916696",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Clover Pin",
    "id": "5960747083030856414",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Clover Pins",
    "id": "cloverpin",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Clown Bear",
    "id": "5935895822435615975",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Coconut Cocktail",
    "id": "5832371318007268701",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Cookie Heart",
    "id": "6001538689543439169",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Cookie Hearts",
    "id": "cookieheart",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Crystal Ball",
    "id": "5841336413697606412",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Crystal Balls",
    "id": "crystalball",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Cupid Charm",
    "id": "5868561433997870501",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Cupid Charms",
    "id": "cupidcharm",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Desk Calendar",
    "id": "5782988952268964995",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Desk Calendars",
    "id": "deskcalendar",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Diamond Ring",
    "id": "5868503709637411929",
    "date": "2026-11-05"
  },
  {
    "kind": "regular",
    "name": "Diamond Ring",
    "id": "5170690322832818290",
    "date": "2026-08-20"
  },
  {
    "kind": "collection",
    "name": "Diamond Rings",
    "id": "diamondring",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Dove Stamp",
    "id": "5832325860073407546",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Durov Figurine",
    "id": "6003477390536213997",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Durov's Cap",
    "id": "5915521180483191380",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Durov’s Caps",
    "id": "durovscap",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Durov's Glasses",
    "id": "5834651202612102354",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Durov’s Glasses",
    "id": "durovsglasses",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Easter Bunny Bear",
    "id": "5969796561943660080",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Easter Cake",
    "id": "5773791997064119815",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Easter Egg",
    "id": "5773668482394620318",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Easter Eggs",
    "id": "easteregg",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Electric Skull",
    "id": "5846192273657692751",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Electric Skulls",
    "id": "electricskull",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Eternal Candle",
    "id": "5821205665758053411",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Eternal Candles",
    "id": "eternalcandle",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Eternal Rose",
    "id": "5882125812596999035",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Eternal Roses",
    "id": "eternalrose",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Evil Eye",
    "id": "5825480571261813595",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Evil Eyes",
    "id": "evileye",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Faith Amulet",
    "id": "6003456431095808759",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Faith Amulets",
    "id": "faithamulet",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Fine Pen",
    "id": "5882129648002794519",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Fine Pens",
    "id": "finepen",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Flying Broom",
    "id": "5837063436634161765",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Flying Brooms",
    "id": "flyingbroom",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Football Bear",
    "id": "5974210632977745012",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Fresh Socks",
    "id": "freshsocks",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Fresh Socks",
    "id": "5895603153683874485",
    "date": "2026-11-05"
  },
  {
    "kind": "regular",
    "name": "Gem",
    "id": "5170521118301225164",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Gem Signet",
    "id": "5859442703032386168",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Gem Signets",
    "id": "gemsignet",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Genie Lamp",
    "id": "5933531623327795414",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Genie Lamps",
    "id": "genielamp",
    "date": "2026-11-08"
  },
  {
    "kind": "regular",
    "name": "Gift Box",
    "id": "5170250947678437525",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Ginger Cookie",
    "id": "5983484377902875708",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Ginger Cookies",
    "id": "gingercookie",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Halloween Bear",
    "id": "5992502615223568003",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Hanging Star",
    "id": "5915733223018594841",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Hanging Stars",
    "id": "hangingstar",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Happy Brownie",
    "id": "6006064678835323371",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Happy Brownies",
    "id": "happybrownie",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Heart Locket",
    "id": "5868455043362980631",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Heart Lockets",
    "id": "heartlocket",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Heroic Helmet",
    "id": "5895328365971244193",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Heroic Helmets",
    "id": "heroichelmet",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Hex Pot",
    "id": "5825801628657124140",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Hex Pots",
    "id": "hexpot",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Holiday Drink",
    "id": "6003735372041814769",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Holiday Drinks",
    "id": "holidaydrink",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Homemade Cake",
    "id": "5783075783622787539",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Homemade Cakes",
    "id": "homemadecake",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Hypno Lollipop",
    "id": "5825895989088617224",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Hypno Lollipops",
    "id": "hypnolollipop",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "I Love U Heart",
    "id": "5801108895304779062",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Ice Cream",
    "id": "5900177027566142759",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Ice Cream Sundae",
    "id": "5897607679345427347",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Ice Creams",
    "id": "icecream",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Input Key",
    "id": "5870972044522291836",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Input Keys",
    "id": "inputkey",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Instant Ramen",
    "id": "6005564615793050414",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Instant Ramens",
    "id": "instantramen",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Intelligence Cup",
    "id": "6046499901846586791",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Intelligence Cups",
    "id": "intelligencecup",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Ion Gem",
    "id": "5843762284240831056",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Ion Gems",
    "id": "iongem",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Ionic Dryer",
    "id": "5933937398953018107",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Ionic Dryers",
    "id": "ionicdryer",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Jack-in-the-Box",
    "id": "6005659564635063386",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Jacks-in-the-Box",
    "id": "jackinthebox",
    "date": "2026-11-08"
  },
  {
    "kind": "collection",
    "name": "Jelly Bunnies",
    "id": "jellybunny",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Jelly Bunny",
    "id": "5915502858152706668",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Jester Hat",
    "id": "5933590374185435592",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Jester Hats",
    "id": "jesterhat",
    "date": "2026-11-08"
  },
  {
    "kind": "collection",
    "name": "Jingle Bells",
    "id": "jinglebells",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Jingle Bells",
    "id": "6001473264306619020",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Jolly Chimp",
    "id": "6005880141270483700",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Jolly Chimps",
    "id": "jollychimp",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Joyful Bundle",
    "id": "5870862540036113469",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Joyful Bundles",
    "id": "joyfulbundle",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Khabib's Papakha",
    "id": "5839094187366024301",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Khabib’s Papakhas",
    "id": "khabibspapakha",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Kissed Frog",
    "id": "5845776576658015084",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Kissed Frogs",
    "id": "kissedfrog",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Liberty Figure",
    "id": "5999298447486747746",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Liberty Figures",
    "id": "libertyfigure",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Light Sword",
    "id": "5897581235231785485",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Light Swords",
    "id": "lightsword",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Lol Pop",
    "id": "5170594532177215681",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Lol Pops",
    "id": "lolpop",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Loot Bag",
    "id": "5868659926187901653",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Loot Bags",
    "id": "lootbag",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Love Candle",
    "id": "5915550639663874519",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Love Candles",
    "id": "lovecandle",
    "date": "2026-11-08"
  },
  {
    "kind": "regular",
    "name": "Love Heart",
    "id": "5170145012310081615",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Love Potion",
    "id": "5868348541058942091",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Love Potions",
    "id": "lovepotion",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Low Rider",
    "id": "6014675319464657779",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Low Riders",
    "id": "lowrider",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Lucky Locket",
    "id": "5872744075014177223",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Lucky Lockets",
    "id": "luckylocket",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Lunar Snake",
    "id": "6028426950047957932",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Lunar Snakes",
    "id": "lunarsnake",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Lush Bouquet",
    "id": "5871002671934079382",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Lush Bouquets",
    "id": "lushbouquet",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Mad Pumpkin",
    "id": "5841632504448025405",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Mad Pumpkins",
    "id": "madpumpkin",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Magic Potion",
    "id": "5846226946928673709",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Magic Potions",
    "id": "magicpotion",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "May Day Flowers",
    "id": "5807641025165919973",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Mighty Arm",
    "id": "5895518353849582541",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Mighty Arms",
    "id": "mightyarm",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Mini Oscar",
    "id": "5879737836550226478",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Mini Oscars",
    "id": "minioscar",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Mirage Lamp",
    "id": "5913351908466098791",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Mirage Lamps",
    "id": "miragelamp",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Money Pot",
    "id": "5963238670868677492",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Money Pots",
    "id": "moneypot",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Mood Pack",
    "id": "5886756255493523118",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Mood Packs",
    "id": "moodpack",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Moon Pendant",
    "id": "5998981470310368313",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Moon Pendants",
    "id": "moonpendant",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Mousse Cake",
    "id": "5935877878062253519",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Mousse Cakes",
    "id": "moussecake",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Myth Mask",
    "id": "5775966332847654507",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Nail Bracelet",
    "id": "5870720080265871962",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Nail Bracelets",
    "id": "nailbracelet",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Neko Helmet",
    "id": "5933793770951673155",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Neko Helmets",
    "id": "nekohelmet",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Party Sparkler",
    "id": "6003643167683903930",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Party Sparklers",
    "id": "partysparkler",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Perfume Bottle",
    "id": "5913517067138499193",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Perfume Bottles",
    "id": "perfumebottle",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Pet Snake",
    "id": "6023917088358269866",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Pet Snakes",
    "id": "petsnake",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Pink Bouquet Bear",
    "id": "5866352046986232958",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Plush Pepe",
    "id": "5936013938331222567",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Plush Pepes",
    "id": "plushpepe",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Pool Float",
    "id": "5832644211639321671",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Pool Floats",
    "id": "poolfloat",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Precious Peach",
    "id": "5933671725160989227",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Precious Peaches",
    "id": "preciouspeach",
    "date": "2026-11-08"
  },
  {
    "kind": "collection",
    "name": "Pretty Posies",
    "id": "prettyposy",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Pretty Posy",
    "id": "5933737850477478635",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Rare Bird",
    "id": "5999116401002939514",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Rare Birds",
    "id": "rarebird",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Record Player",
    "id": "5856973938650776169",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Record Players",
    "id": "recordplayer",
    "date": "2026-11-08"
  },
  {
    "kind": "regular",
    "name": "Red Rose",
    "id": "5168103777563050263",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Red Star",
    "id": "5830323722413671504",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Resistance Dog",
    "id": "5832279504491381684",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Resistance Dogs",
    "id": "resistancedog",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Restless Jar",
    "id": "5870784783948186838",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Restless Jars",
    "id": "restlessjar",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "RIP Tombstone",
    "id": "5775955135867913556",
    "date": "2026-11-05"
  },
  {
    "kind": "regular",
    "name": "Rocket",
    "id": "5170564780938756245",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Rose Figure 8",
    "id": "5933770397739647689",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Sakura Flower",
    "id": "5167939598143193218",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Sakura Flowers",
    "id": "sakuraflower",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Sand Castle",
    "id": "5834918435477259676",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Santa Hat",
    "id": "5983471780763796287",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Santa Hat Bear",
    "id": "5956217000635139069",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Santa Hats",
    "id": "santahat",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Scared Cat",
    "id": "5837059369300132790",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Scared Cats",
    "id": "scaredcat",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Sharp Tongue",
    "id": "5841689550203650524",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Sharp Tongues",
    "id": "sharptongue",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Signet Ring",
    "id": "5936085638515261992",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Signet Rings",
    "id": "signetring",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Skull Flower",
    "id": "5839038009193792264",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Skull Flowers",
    "id": "skullflower",
    "date": "2026-11-08"
  },
  {
    "kind": "collection",
    "name": "Sky Stilettos",
    "id": "skystilettos",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Sky Stilettos",
    "id": "5870947077877400011",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Sleigh Bell",
    "id": "5981026247860290310",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Sleigh Bells",
    "id": "sleighbell",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Snake Box",
    "id": "6023679164349940429",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Snake Boxes",
    "id": "snakebox",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Snoop Cigar",
    "id": "6012435906336654262",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Snoop Cigars",
    "id": "snoopcigar",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Snoop Dogg",
    "id": "6014591077976114307",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Snoop Doggs",
    "id": "snoopdogg",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Snow Globe",
    "id": "5981132629905245483",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Snow Globes",
    "id": "snowglobe",
    "date": "2026-11-08"
  },
  {
    "kind": "collection",
    "name": "Snow Mittens",
    "id": "snowmittens",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Snow Mittens",
    "id": "5980789805615678057",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Soldier Bear",
    "id": "6046178578163303744",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Spiced Wine",
    "id": "5913442287462908725",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Spiced Wines",
    "id": "spicedwine",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Spring Basket",
    "id": "5773725897517433693",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Spring Baskets",
    "id": "springbasket",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Spy Agaric",
    "id": "5821261908354794038",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Spy Agarics",
    "id": "spyagaric",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "St. Patrick's Bear",
    "id": "5893356958802511476",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Star Notepad",
    "id": "5936017773737018241",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Star Notepads",
    "id": "starnotepad",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Stellar Rocket",
    "id": "6042113507581755979",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Stellar Rockets",
    "id": "stellarrocket",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Surge Board",
    "id": "5832497899283415733",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Surge Boards",
    "id": "surgeboard",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Swag Bag",
    "id": "6012607142387778152",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Swag Bags",
    "id": "swagbag",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Swiss Watch",
    "id": "5936043693864651359",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Swiss Watches",
    "id": "swisswatch",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Tama Gadget",
    "id": "6023752243218481939",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Tama Gadgets",
    "id": "tamagadget",
    "date": "2026-11-08"
  },
  {
    "kind": "regular",
    "name": "Teddy Bear",
    "id": "5170233102089322756",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "Telegram Pin",
    "id": "5818708013426410448",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Timeless Book",
    "id": "5886387158889005864",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Timeless Books",
    "id": "timelessbook",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Top Hat",
    "id": "5897593557492957738",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Top Hats",
    "id": "tophat",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Toy Bear",
    "id": "5868220813026526561",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Toy Bears",
    "id": "toybear",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Trapped Heart",
    "id": "5841391256135008713",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Trapped Hearts",
    "id": "trappedheart",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Trojan Horse",
    "id": "5956308547863052791",
    "date": "2026-11-05"
  },
  {
    "kind": "regular",
    "name": "Trophy",
    "id": "5168043875654172773",
    "date": "2026-08-20"
  },
  {
    "kind": "limited",
    "name": "UFC Strike",
    "id": "5882260270843168924",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "UFC Strikes",
    "id": "ufcstrike",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Valentine Box",
    "id": "5868595669182186720",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Valentine Boxes",
    "id": "valentinebox",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Vampire Coffin",
    "id": "5776227780391864916",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Vice Cream",
    "id": "5898012527257715797",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Vice Creams",
    "id": "vicecream",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Victory Medal",
    "id": "5830340739074097859",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Victory Medals",
    "id": "victorymedal",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Vintage Cigar",
    "id": "5857140566201991735",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Vintage Cigars",
    "id": "vintagecigar",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Voodoo Doll",
    "id": "5836780359634649414",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Voodoo Dolls",
    "id": "voodoodoll",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Westside Sign",
    "id": "6014697240977737490",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Westside Signs",
    "id": "westsidesign",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Whip Cupcake",
    "id": "5933543975653737112",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Whip Cupcakes",
    "id": "whipcupcake",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "White Heart Bear",
    "id": "5800655655995968830",
    "date": "2026-11-05"
  },
  {
    "kind": "limited",
    "name": "Winter Wreath",
    "id": "5983259145522906006",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Winter Wreaths",
    "id": "winterwreath",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Witch Hat",
    "id": "5821384757304362229",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Witch Hats",
    "id": "witchhat",
    "date": "2026-11-08"
  },
  {
    "kind": "limited",
    "name": "Xmas Stocking",
    "id": "6003767644426076664",
    "date": "2026-11-05"
  },
  {
    "kind": "collection",
    "name": "Xmas Stockings",
    "id": "xmasstocking",
    "date": "2026-11-08"
  }
];
const labels: Record<Kind, string> = { collection: "Collection", limited: "Limited gift", regular: "Regular gift" };

export function TelegramGiftReference() {
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState<Kind | "all">("all");
  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return entries.filter((row) => (kind === "all" || row.kind === kind) &&
      (row.name.toLowerCase().includes(needle) || row.id.toLowerCase().includes(needle)));
  }, [query, kind]);
  return <section>
    <p>Telegram gift reference — public descriptive metadata, not imported gifts. Artwork and collectible attributes are not included. Snapshot dates are shown for each entry.</p>
    <QueryPanel>
      <div className="toolbar">
        <label className="searchbox"><input aria-label="Search reference gifts" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search name or ID" /></label>
        <label><span>Type </span><select value={kind} onChange={(event) => setKind(event.target.value as Kind | "all")}>
          <option value="all">All</option><option value="regular">Regular gifts</option><option value="limited">Limited gifts</option><option value="collection">Collections</option>
        </select></label>
        <span>{filtered.length} / {entries.length} reference entries</span>
      </div>
    </QueryPanel>
    <div style={{overflowX:"auto"}}><table><thead><tr><th>Name</th><th>Type</th><th>Reference identifier</th><th>Snapshot</th></tr></thead>
      <tbody>{filtered.map((row) => <tr key={row.kind + ":" + row.id}><td>{row.name}</td><td>{labels[row.kind]}</td><td>{row.id}</td><td>{row.date}</td></tr>)}</tbody>
    </table></div>
    {filtered.length === 0 && <p>No matching reference entries.</p>}
    <p>Data: Gift Club (2026), Telegram Gifts and Stars Dataset, CC BY 4.0. <a href="https://github.com/gift-club/telegram-gifts-dataset/tree/main/data" target="_blank" rel="noreferrer">Dataset source</a>. Adapted to include descriptive fields only.</p>
  </section>;
}
