import re

from .errors import ServiceError

DIET_ALIASES={
    "veg":"veg",
    "vegetarian":"veg",
    "jain":"jain",
    "egg":"eggetarian",
    "eggetarian":"eggetarian",
    "nonveg":"nonveg",
    "nonvegetarian":"nonveg",
}

#the dishes each diet may eat (jain has one extra check in diet_problem)
ALLOWED_VEG_TYPES={
    "veg":{"veg"},
    "jain":{"veg"},
    "eggetarian":{"veg","egg"},
    "nonveg":{"veg","egg","nonveg"},
}

#dataset allergen -> other words people use for it, or that show it in a dish name
ALLERGEN_WORDS={
    "dairy":{"milk","lactose","cheese","paneer","butter","ghee","cream","curd","yogurt","yoghurt","dahi","lassi"},
    "gluten":{"wheat","maida","atta","bread","naan","roti","paratha"},
    "soy":{"soya","soybean","tofu"},
    "peanut":{"groundnut","moongphali"},
    "tree_nut":{"treenut","almond","badam","cashew","kaju","walnut","pistachio","pista","hazelnut","pecan"},
    "egg":{"omelette"},
    "shellfish":{"prawn","shrimp","crab","lobster"},
    "fish":set(),
}

#words that cover more than one allergen
ALLERGEN_GROUPS={
    "nut":{"peanut","tree_nut"},
    "seafood":{"shellfish","fish"},
}

ALLERGEN_LOOKUP={
    **{name:{name} for name in ALLERGEN_WORDS},
    **{word:{name} for name,words in ALLERGEN_WORDS.items() for word in words},
    **ALLERGEN_GROUPS,
}


def normalize_diet(diet:str)->str:
    key=re.sub(r"[\s_-]+","",diet.casefold())

    if key not in DIET_ALIASES:
        raise ValueError("Diet must be one of: veg, jain, eggetarian, nonveg")

    return DIET_ALIASES[key]


def split_words(text:str)->list[str]:
    """'Tree-Nuts' -> ['tree','nut']"""
    words=re.findall(r"[^\W_]+",text.casefold())
    return [
        word[:-1] if len(word)>3 and word.endswith("s") and not word.endswith("ss") else word
        for word in words
    ]


def normalize_allergens(allergens:list[str] | None)->list[str]:
    result=set()

    for entry in allergens or []:
        for part in re.split(r"[,;/&]|\band\b",entry.casefold()):
            words=split_words(part)
            if not words:
                continue

            phrase="_".join(words)

            if phrase in ALLERGEN_LOOKUP:
                result|=ALLERGEN_LOOKUP[phrase]
                continue

            #"cow milk" -> dairy, "gluten free" -> gluten
            known=[ALLERGEN_LOOKUP[word] for word in words if word in ALLERGEN_LOOKUP]

            if known:
                result|=set().union(*known)
            else:
                result.add(phrase)

    return sorted(result)


def allergen_conflicts(avoid:list[str],dish)->list[str]:
    """Checks the dish tags, and the dish name as a safety net."""
    avoid=set(normalize_allergens(avoid))
    tagged=set(normalize_allergens(dish.allergens))
    words=split_words(dish.name)
    name="_"+"_".join(words)+"_"

    return sorted(
        allergen for allergen in avoid
        if allergen in tagged
        or f"_{allergen}_" in name
        or ALLERGEN_WORDS.get(allergen,set()).intersection(words)
    )


def diet_problem(diet:str,dish)->str | None:
    diet=normalize_diet(diet)

    if dish.veg_type not in ALLOWED_VEG_TYPES[diet]:
        return f"{dish.veg_type} dish does not fit a {diet} diet"

    if diet=="jain" and not dish.jain_friendly:
        return "not Jain-friendly"

    return None


def blocked_reason(user,dish,exclude_allergens:list[str] | None=None)->str | None:
    """Why this user must not get this dish, or None when it is safe."""
    problem=diet_problem(user.diet,dish)
    if problem:
        return problem

    conflicts=allergen_conflicts(
        [*(user.allergens or []),*(exclude_allergens or [])],dish
    )
    if conflicts:
        return f"contains {', '.join(conflicts)}"

    return None


def check_restaurant_open(restaurant):
    if not restaurant or not restaurant.is_open:
        raise ServiceError(
            "RESTAURANT_CLOSED","This restaurant is currently closed",
            "Choose a restaurant that is open",
        )


def check_dish_allowed(user,dish,exclude_allergens:list[str] | None=None):
    reason=blocked_reason(user,dish,exclude_allergens)

    if reason:
        code="DIET_CONFLICT" if diet_problem(user.diet,dish) else "ALLERGEN_CONFLICT"
        raise ServiceError(
            code,f"{dish.name} is not allowed: {reason}",
            "Offer the user a safe alternative",
        )
