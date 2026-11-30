"""Provider 0: a deterministic, rule-based "stylist" that needs no API key and no model file.

It speaks the same protocol as a real LLM (JSON in, JSON string out), so the whole pipeline -
prompt, parsing, validation, storage, UI - can be developed, demoed and tested offline.
"""
import json
from typing import Any

from app.core.exceptions import LLMError
from app.llm.base import BaseLLMProvider, Message

STYLES: dict[str, dict[str, Any]] = {
    "minimalist": {
        "label": "Minimalist",
        "summary": "Clean lines, neutral tones and quietly well-fitted basics.",
        "tops": ["Plain heavyweight cotton tee", "Fine-knit crew-neck sweater", "Crisp white poplin shirt"],
        "bottoms": ["Straight-leg charcoal trousers", "Slim black chinos", "Relaxed beige trousers"],
        "footwear": ["White leather sneakers", "Black leather loafers", "Minimal suede derbies"],
        "accessories": ["Slim analog watch", "Plain leather belt", "Simple canvas tote"],
        "palette": ["white", "black", "charcoal", "beige"],
    },
    "streetwear": {
        "label": "Streetwear",
        "summary": "Relaxed proportions, bold graphics and statement sneakers.",
        "tops": ["Oversized graphic tee", "Boxy hoodie", "Heavyweight mock-neck sweatshirt"],
        "bottoms": ["Wide-leg cargo pants", "Relaxed-fit washed jeans", "Technical nylon joggers"],
        "footwear": ["Chunky retro sneakers", "High-top canvas sneakers", "Skate shoes"],
        "accessories": ["Crossbody utility bag", "Knit beanie", "Chain necklace"],
        "palette": ["black", "olive", "grey", "off-white"],
        "outerwear": {
            "winter": ["Oversized puffer jacket", "Fleece-lined heavyweight hoodie"],
            "autumn": ["Varsity jacket", "Coach jacket"],
            "spring": ["Washed denim trucker jacket", "Lightweight windbreaker"],
            "summer": [],
        },
    },
    "classic": {
        "label": "Classic",
        "summary": "Timeless tailoring and refined, polished pieces that never date.",
        "tops": ["Crisp white oxford shirt", "Fine merino turtleneck", "Light blue dress shirt"],
        "bottoms": ["Tailored navy wool trousers", "Charcoal flannel trousers", "Slim grey dress trousers"],
        "footwear": ["Black leather oxford shoes", "Brown leather loafers", "Polished chelsea boots"],
        "accessories": ["Leather belt", "Minimal dress watch", "Silk pocket square"],
        "palette": ["navy", "white", "charcoal", "camel"],
        "outerwear": {
            "winter": ["Tailored wool overcoat", "Cashmere-blend topcoat"],
            "autumn": ["Classic trench coat", "Single-breasted overcoat"],
            "spring": ["Cotton trench coat", "Lightweight unstructured blazer"],
            "summer": [],
        },
    },
    "sporty": {
        "label": "Sporty",
        "summary": "Technical fabrics and athletic cuts that move as much as you do.",
        "tops": ["Breathable performance tee", "Quarter-zip training top", "Lightweight zip hoodie"],
        "bottoms": ["Tapered track pants", "Stretch training shorts", "Joggers in a technical fabric"],
        "footwear": ["Cushioned running shoes", "Minimal training sneakers", "Retro runner sneakers"],
        "accessories": ["Sport watch", "Baseball cap", "Compact gym backpack"],
        "palette": ["black", "grey", "royal blue", "white"],
        "outerwear": {
            "winter": ["Insulated running jacket", "Thermal zip hoodie"],
            "autumn": ["Lightweight track jacket", "Water-resistant shell"],
            "spring": ["Packable windbreaker", "Light running jacket"],
            "summer": [],
        },
    },
    "bohemian": {
        "label": "Bohemian",
        "summary": "Flowing silhouettes, natural fabrics and earthy, handcrafted details.",
        "tops": ["Embroidered cotton blouse", "Loose linen button-up", "Crochet-trim tunic"],
        "bottoms": ["Wide-leg linen trousers", "Relaxed patterned trousers", "Washed straight-leg jeans"],
        "footwear": ["Suede ankle boots", "Leather sandals", "Woven leather slip-ons"],
        "accessories": ["Layered pendant necklaces", "Woven shoulder bag", "Wide-brim felt hat"],
        "palette": ["terracotta", "cream", "olive", "mustard"],
    },
    "smart_casual": {
        "label": "Smart Casual",
        "summary": "Polished yet relaxed: sharp enough for the office, easy enough for after.",
        "tops": ["Oxford button-down shirt", "Merino polo", "Fine-knit crew-neck sweater"],
        "bottoms": ["Slim-fit chinos", "Dark indigo straight jeans", "Tapered stone trousers"],
        "footwear": ["Clean leather sneakers", "Suede desert boots", "Penny loafers"],
        "accessories": ["Leather-strap watch", "Woven belt", "Leather card holder"],
        "palette": ["navy", "stone", "white", "olive"],
    },
}

DEFAULT_OUTERWEAR: dict[str, list[str]] = {
    "winter": ["Wool overcoat", "Insulated puffer jacket", "Padded parka"],
    "autumn": ["Light bomber jacket", "Waxed field jacket", "Unstructured trench coat"],
    "spring": ["Light denim jacket", "Unlined chore jacket", "Packable windbreaker"],
    "summer": [],
}

# Style used when the user selects "any", chosen from the occasion.
OCCASION_DEFAULT_STYLE = {
    "casual": "minimalist",
    "work": "smart_casual",
    "formal": "classic",
    "party": "streetwear",
    "date": "smart_casual",
    "sport": "sporty",
    "travel": "minimalist",
}

# For female profiles, one bottom option is swapped for a skirt / wide-leg alternative.
FEMALE_ALT_BOTTOM = {
    "minimalist": "Wide-leg crepe trousers",
    "classic": "Tailored pencil skirt",
    "bohemian": "Flowing tiered maxi skirt",
    "smart_casual": "Pleated midi skirt",
}

OUTFIT_TITLES = ["Signature Look", "Fresh Alternative", "Bold Option", "Easy Layers", "Weekend Twist"]

WHY_TEMPLATES = [
    "Built around {label} staples, this outfit is easy to repeat and suits a {occasion} setting in {season}.",
    "A fresh take on the {label} look: the footwear and layers keep it practical for {season}.",
    "This option adds more personality while staying appropriate for a {occasion} occasion.",
]

UNDERTONE_TIPS = {
    "warm": "Earth tones such as camel, olive and rust flatter warm undertones.",
    "cool": "Navy, grey, emerald and cool pastels work well with cool undertones.",
    "neutral": "Your undertone is flexible, so you can freely mix warm and cool colors.",
}

BODY_TIPS = {
    "slim": "Layering adds dimension: try an open overshirt or a textured knit over a tee.",
    "athletic": "Tailored (not oversized) cuts show off your frame without feeling tight.",
    "broad": "Fabrics with a little drape and a clean shoulder line keep silhouettes balanced.",
    "curvy": "Stretch fabrics and a defined waistline highlight your shape comfortably.",
    "plus_size": "Structured fabrics and a tailored fit look sharper than loose volume.",
}

SEASON_TIPS = {
    "summer": "Choose breathable fabrics such as linen and cotton to stay cool.",
    "winter": "Layer thin thermal pieces under knits instead of relying on one bulky layer.",
    "autumn": "Mix textures (wool, suede, denim) to make a simple palette feel rich.",
    "spring": "Keep a light layer on hand; spring temperatures change quickly during the day.",
}

BUDGET_TIPS = {
    "low": "Invest in 2-3 versatile basics and look at second-hand or end-of-season sales.",
    "high": "Spend on fit and fabric quality for core pieces; tailoring makes the biggest difference.",
}


def _pick(items: list[str], index: int) -> str:
    return items[index % len(items)]


class MockProvider(BaseLLMProvider):
    name = "mock"

    def __init__(self, outfit_count: int = 3) -> None:
        self.outfit_count = outfit_count

    async def complete(self, messages: list[Message]) -> str:
        profile = self._extract_profile(messages)
        return json.dumps(self._build(profile), ensure_ascii=False)

    @staticmethod
    def _extract_profile(messages: list[Message]) -> dict[str, Any]:
        for message in messages:
            if message["role"] == "user":
                try:
                    return json.loads(message["content"])["user_profile"]
                except (ValueError, KeyError, TypeError):
                    break
        raise LLMError("Mock provider could not read the user profile from the prompt.")

    @staticmethod
    def _pick_style(profile: dict[str, Any]) -> tuple[str, bool]:
        """Return (style_key, was_adjusted_for_occasion)."""
        occasion = profile["occasion"]
        preference = profile.get("style_preference", "any")
        if occasion == "sport":
            return "sporty", preference not in ("any", "sporty")
        if preference == "any":
            return OCCASION_DEFAULT_STYLE[occasion], False
        if occasion == "formal" and preference not in ("classic", "smart_casual"):
            return "classic", True
        return preference, False

    def _build(self, profile: dict[str, Any]) -> dict[str, Any]:
        style_key, adjusted = self._pick_style(profile)
        style = STYLES[style_key]
        occasion, season = profile["occasion"], profile["season"]
        favorites: list[str] = profile.get("favorite_colors") or []

        bottoms = list(style["bottoms"])
        if profile.get("gender") == "female" and style_key in FEMALE_ALT_BOTTOM:
            bottoms[1] = FEMALE_ALT_BOTTOM[style_key]

        outerwear_options = style.get("outerwear", DEFAULT_OUTERWEAR)[season]

        outfits = []
        for i in range(self.outfit_count):
            colors = favorites[:1] + [style["palette"][(i + j) % len(style["palette"])] for j in range(3)]
            colors = list(dict.fromkeys(colors))[:4]
            outfits.append(
                {
                    "title": OUTFIT_TITLES[i % len(OUTFIT_TITLES)],
                    "top": _pick(style["tops"], i),
                    "bottom": _pick(bottoms, i),
                    "outerwear": _pick(outerwear_options, i) if outerwear_options else None,
                    "footwear": _pick(style["footwear"], i),
                    "accessories": [_pick(style["accessories"], i), _pick(style["accessories"], i + 1)],
                    "colors": colors,
                    "why_it_works": _pick(WHY_TEMPLATES, i).format(
                        label=style["label"], occasion=occasion, season=season
                    ),
                }
            )

        summary = f"{style['summary']} Tailored for a {occasion} occasion in {season}."
        if adjusted:
            summary += " We adjusted your preferred style slightly to suit the occasion."

        return {
            "style_name": style["label"],
            "summary": summary,
            "outfits": outfits,
            "tips": self._tips(profile),
        }

    @staticmethod
    def _tips(profile: dict[str, Any]) -> list[str]:
        tips: list[str] = []
        height = profile.get("height_cm", 0)
        if height and height < 165:
            tips.append("High-rise bottoms and tucked or cropped tops visually lengthen your legs.")
        elif height > 188:
            tips.append("Look for longer inseams and sleeves, and use layers to balance your proportions.")
        if profile.get("body_type") in BODY_TIPS:
            tips.append(BODY_TIPS[profile["body_type"]])
        if profile.get("skin_undertone") in UNDERTONE_TIPS:
            tips.append(UNDERTONE_TIPS[profile["skin_undertone"]])
        tips.append(SEASON_TIPS[profile["season"]])
        if profile.get("budget") in BUDGET_TIPS:
            tips.append(BUDGET_TIPS[profile["budget"]])
        return tips[:5]
