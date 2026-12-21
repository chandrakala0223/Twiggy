export const FALLBACK_FOOD_IMAGE = "/images/dish_fallback.svg";

const DISH_IMAGE_MAP = {
  "aloo paratha": "/images/dishes/aloo_paratha.jpg",
  "bhel puri": "/images/dishes/bhel_puri.jpg",
  "butter chicken": "/images/dishes/butter_chicken.jpg",
  "chettinad chicken": "/images/dishes/chettinad_chicken.jpg",
  "chicken kathi roll": "/images/dishes/chicken_kathi_roll.jpg",
  "chilli paneer": "/images/dishes/chilli_paneer.jpg",
  "chocolate brownie": "/images/dishes/chocolate_brownie.jpg",
  "chole bhature": "/images/dishes/chole_bhature.jpg",
  "crab masala": "/images/dishes/crab_masala.jpg",
  "dabeli": "/images/dishes/dabeli.jpg",
  "dal makhani": "/images/dishes/dal_makhani.jpg",
  "egg biryani": "/images/dishes/egg_biryani.jpg",
  "egg fried rice": "/images/dishes/egg_fried_rice.jpg",
  "fish fry": "/images/dishes/fish_fry.jpg",
  "fruit custard": "/images/dishes/fruit_custard.jpg",
  "grilled chicken bowl": "/images/dishes/grilled_chicken_bowl.jpg",
  "gulab jamun": "/images/dishes/gulab_jamun.jpg",
  "hyderabadi chicken biryani": "/images/dishes/hyderabadi_chicken_biryani.jpg",
  "idli sambar": "/images/dishes/idli_sambar.jpg",
  "jeera rice": "/images/dishes/jeera_rice.jpg",
  "kadai paneer": "/images/dishes/kadai_paneer.jpg",
  "kung pao chicken": "/images/dishes/kung_pao_chicken.jpg",
  "lemon rice": "/images/dishes/lemon_rice.jpg",
  "masala dosa": "/images/dishes/masala_dosa.jpg",
  "medu vada": "/images/dishes/medu_vada.jpg",
  "millet khichdi": "/images/dishes/millet_khichdi.jpg",
  "mutton biryani": "/images/dishes/mutton_biryani.jpg",
  "mysore masala dosa": "/images/dishes/mysore_masala_dosa.jpg",
  "paneer biryani": "/images/dishes/paneer_biryani.jpg",
  "paneer butter masala": "/images/dishes/paneer_butter_masala.jpg",
  "paneer tikka salad": "/images/dishes/paneer_tikka_salad.jpg",
  "pani puri": "/images/dishes/pani_puri.jpg",
  "pav bhaji": "/images/dishes/pav_bhaji.jpg",
  "peanut chikki": "/images/dishes/peanut_chikki.jpg",
  "prawn curry": "/images/dishes/prawn_curry.jpg",
  "quinoa salad": "/images/dishes/quinoa_salad.jpg",
  "rasmalai": "/images/dishes/rasmalai.jpg",
  "rava upma": "/images/dishes/rava_upma.jpg",
  "rogan josh": "/images/dishes/rogan_josh.jpg",
  "schezwan fried rice": "/images/dishes/schezwan_fried_rice.jpg",
  "sprouts chaat": "/images/dishes/sprouts_chaat.jpg",
  "vada pav": "/images/dishes/vada_pav.jpg",
  "veg dum biryani": "/images/dishes/veg_dum_biryani.jpg",
  "veg hakka noodles": "/images/dishes/veg_hakka_noodles.jpg",
  "veg manchurian": "/images/dishes/veg_manchurian.jpg",
  "veg thali": "/images/dishes/veg_thali.jpg",
};

export function getDishImage(dishName = "") {
  const baseName = String(dishName || "")
    .split(" (")[0]
    .trim()
    .toLowerCase();

  if (DISH_IMAGE_MAP[baseName]) {
    return DISH_IMAGE_MAP[baseName];
  }

  for (const [key, path] of Object.entries(DISH_IMAGE_MAP)) {
    if (baseName.includes(key)) {
      return path;
    }
  }

  return FALLBACK_FOOD_IMAGE;
}
