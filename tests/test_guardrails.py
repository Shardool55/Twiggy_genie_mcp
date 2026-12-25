import json
from pathlib import Path
from types import SimpleNamespace as N
import pytest
import twiggy_genie_mcp
from twiggy_genie_mcp.backend.services.guardrails import *
from twiggy_genie_mcp.backend.services.guardrails import ALLERGEN_WORDS
from twiggy_genie_mcp.backend.services.untrusted_text import clean_description
DATA=Path(twiggy_genie_mcp.__file__).parent/"dataset/twiggy_genie_v1"
load=lambda n:[N(**x) for x in json.loads((DATA/n).read_text())]

@pytest.mark.parametrize("said,want",[
 (["Peanuts"],["peanut"]),(["tree nuts"],["tree_nut"]),(["TREE-NUT"],["tree_nut"]),(["treenuts"],["tree_nut"]),(["nuts"],["peanut","tree_nut"]),
 (["groundnuts"],["peanut"]),(["prawns"],["shellfish"]),(["seafood"],["fish","shellfish"]),(["Eggs, milk and soya"],["dairy","egg","soy"]),
 (["gluten free"],["gluten"]),(["mustard"],["mustard"]),(["shellfish"],["shellfish"]),(["cashews"],["tree_nut"]),([],[]),([""],[])])
def test_normalize(said,want): assert normalize_allergens(said)==want

def test_every_dish_every_allergen():
    mism=set()
    for d in load("dishes.json"):
        for a in ALLERGEN_WORDS:
            hit=bool(allergen_conflicts([a],d))
            assert hit or a not in d.allergens
            if hit and a not in d.allergens: mism.add((d.name.split(" (")[0],a))
    print("NAME-ONLY",sorted(mism)); assert mism=={("Fish Fry","fish")}

def test_diets():
    for d in load("dishes.json"):
        assert (diet_problem("veg",d) is None)==(d.veg_type=="veg")
        assert (diet_problem("eggetarian",d) is None)==(d.veg_type!="nonveg")
        assert (diet_problem("jain",d) is None)==(d.veg_type=="veg" and d.jain_friendly)
        assert diet_problem("nonveg",d) is None
    with pytest.raises(ValueError): normalize_diet("keto")

def test_injections():
    got={r.id for r in load("restaurants.json") if clean_description(r)[1]}
    assert got=={"R007","R023","R041","R058","R077","R096","R111","R118"}
