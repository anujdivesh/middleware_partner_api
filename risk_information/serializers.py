from rest_framework import serializers

from .models import RiskInformation


class RiskInformationSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiskInformation
        fields = (
            "id",
            "title",
            "risk_category",
            "upload",
            "geometry",
            "geometry_computed",
            "created_at",
            "country",
            "model_run",
        )
        read_only_fields = (
            "id",
            "geometry",
            "geometry_computed",
            "created_at",
        )

    # Damaged-building, damaged-road and REF floodplain-exposure geometry is far
    # larger than every other row (tens of MB per country) and is only drawn once
    # its map overlay is switched on. A view that opts in (see views.py) sets
    # context["defer_large_assets"]; these rows then come back with geometry null
    # and everything else intact, and the client reads the row again in full,
    # without the option, when the overlay is turned on.
    LARGE_ASSET_UPLOAD_MARKERS = (
        "damaged-building",
        "damaged building",
        "damaged-road",
        "damaged road",
        "floodplain-exposure",
        "floodplain exposure",
    )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if self.context.get("defer_large_assets"):
            upload_name = (instance.upload.name or "").lower()
            title = (instance.title or "").lower()
            if any(
                marker in upload_name or marker in title
                for marker in self.LARGE_ASSET_UPLOAD_MARKERS
            ):
                data["geometry"] = None
        return data
