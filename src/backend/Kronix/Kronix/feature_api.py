"""
API endpoints for feature configuration.
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .feature_config import get_user_feature_config


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_feature_config(request):
    """
    API endpoint to get feature configuration for the current user.

    Returns:
        JSON response containing feature configuration based on user role
    """
    try:
        config = get_user_feature_config(request.user)
        return Response(config, status=status.HTTP_200_OK)
    except Exception as e:
        return Response(
            {"error": f"Failed to get feature configuration: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
