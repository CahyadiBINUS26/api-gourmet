from rest_framework import serializers
from rest_framework.authtoken.models import Token
# from apps.essentials.models import Recommendation, FeedingCalculation
from apps.essentials.constant import DIET_MAPPING, PRIMARY_GOAL_MAPPING
from apps.essentials.models import Recommendation
from apps.essentials.product_suggestion_utils import build_reasoning_list
from apps.products.serializers import ProductListSerializer
from .utils import (
    calculate_dog_nutrition_plan,
    suggest_products_for_dog,
)


# class TokenSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Token
#         fields = ['key', 'user']

class RecommendationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recommendation
        fields = '__all__'
        read_only_fields = ['user', 'created_at', 'updated_at']

# class FeedingCalculationSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = FeedingCalculation
#         fields = '__all__'


class DogQuestionnaireSerializer(serializers.Serializer):
    # direct from the FE wizard
    dog_name = serializers.CharField()
    sex = serializers.ChoiceField(choices=["male", "female"])

    body_condition_ui = serializers.ChoiceField(
        choices=["very-thin", "thin", "just-right", "husky", "chubby"]
    )

    primary_goal = serializers.ChoiceField(
        choices=[
            "maintain_puppy_health",
            "achieve_healthy_weight",
            "eliminate_picky_eating",
            "reduce_allergic_reaction",
            "improve_digestion",
            "boost_wellness",
        ]
    )

    activity_level_ui = serializers.ChoiceField(
        choices=["light", "moderate", "high"]
    )

    breeds = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=True,
        required=False,
    )

    current_diet = serializers.ChoiceField(
        choices=["kibble", "wet", "cooked", "raw"]
    )

    birth_month = serializers.IntegerField(min_value=1, max_value=12)
    birth_year = serializers.IntegerField(min_value=1990)

    avoid_proteins = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=True,
        required=False,
    )

    weight_grams = serializers.FloatField(min_value=1)
    neutered = serializers.BooleanField()

    meals_per_day = serializers.IntegerField(min_value=1)

    fresh_food_type = serializers.ChoiceField(
        choices=["dehydrated_premium", "raw_premium"]
    )

    # helpers

    def _map_body_condition(self, ui_value: str) -> str:
        if ui_value in ["very-thin", "thin"]:
            return "underweight"
        if ui_value in ["husky", "chubby"]:
            return "overweight"
        return "normal"

    def _map_activity_level(self, ui_value: str) -> str:
        if ui_value == "light":
            return "Rendah"
        if ui_value == "high":
            return "Tinggi"
        return "Normal"

    def _map_formatted_primary_goal(self, primary_goal: str) -> str:
        goal_data = PRIMARY_GOAL_MAPPING[primary_goal]
        return goal_data

    def _map_formatted_diet(self, diet: str) -> str:
        diet_data = DIET_MAPPING[diet]
        return diet_data
    # main

    def get_plan(self) -> dict:
        request = self.context.get('request')
        data = self.validated_data

        body_condition = self._map_body_condition(data["body_condition_ui"])
        activity_level = self._map_activity_level(data["activity_level_ui"])
        weight_kg = data["weight_grams"] / 1000.0

        dog = {
            "name": data["dog_name"],
            "weight_kg": weight_kg,
            "breed": ", ".join(data.get("breeds") or []),
            "sex": data["sex"],
            "neutered": data["neutered"],
            "activity_level": activity_level,
            "body_condition": body_condition,
            "breeds": data.get("breeds") or [],
            "birth_month": data["birth_month"],
            "birth_year": data["birth_year"],
        }

        avoid_proteins = data.get("avoid_proteins") or []
        health = {
            "primary_goal": data["primary_goal"],
            "allergy_proteins": avoid_proteins,
        }

        if data["primary_goal"] == "achieve_healthy_weight" or body_condition == "overweight":
            health["has_obesity"] = True

        if data["primary_goal"] == "reduce_allergic_reaction" or avoid_proteins:
            health["has_allergies"] = True

        if data["primary_goal"] == "improve_digestion":
            health["stool_quality"] = "soft"

        meals_per_day = data["meals_per_day"] or 2

        # 1) get product suggestions (and top kcal_per_100g, if available)
        suggestions, kcal_from_top = suggest_products_for_dog(
            primary_goal=data["primary_goal"],
            avoid_proteins=avoid_proteins,
            current_diet=data["current_diet"],
            fresh_food_type=data["fresh_food_type"],
            limit=4,
            user=request.user if request else None,
        )

        # 2) run "pro" calculator with that kcal density
        plan = calculate_dog_nutrition_plan(
            dog=dog,
            health=health,
            kcal_per_100g=kcal_from_top,
            meals_per_day=meals_per_day,
        )

        # 3) enrich response for FE
        plan["nutrition_profile"] = {
            "primary_goal": self._map_formatted_primary_goal(data["primary_goal"]),
            "avoid_ingredients": avoid_proteins,
            "current_diet": self._map_formatted_diet(data["current_diet"]),
            "fresh_food_type": data["fresh_food_type"],
        }

        plan["product_suggestions"] = []

        product_context = {
            'request': request,
            'min_price_filter': None,
            'max_price_filter': None,
        }

        for s in suggestions:
            product = s["raw_product"]

            reasoning = build_reasoning_list(
                product=product,
                dog_summary=plan["dog_summary"],
                primary_goal=data["primary_goal"],
                avoid_ingredients=avoid_proteins,
            )

            product_serializer = ProductListSerializer(
                product, context=product_context)
            product_data = product_serializer.data

            plan["product_suggestions"].append(
                {
                    "product": product_data,
                    "kcal_per_100g": s["kcal_per_100g"],
                    "short_description": s["short_description"],
                    "reason": reasoning,
                }
            )

        return plan
