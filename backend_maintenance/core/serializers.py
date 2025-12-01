from rest_framework import serializers
from .models import SensorData, MaintenancePersonnel, TrainingFeedback, Alert, ChatMessage

class SensorDataInputSerializer(serializers.Serializer):
    current_intensity = serializers.FloatField(required=True)
    temperature_motor = serializers.FloatField(required=True)
    vibration_motor = serializers.FloatField(required=True)
    temperature_opposite = serializers.FloatField(required=True)
    vibration_opposite = serializers.FloatField(required=True)
    opening_flaps = serializers.FloatField(required=True)

class PersonnelSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenancePersonnel
        fields = '__all__'

class TrainingFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrainingFeedback
        fields = '__all__'

class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = '__all__'

class SensorDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = SensorData
        fields = '__all__'

class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = '__all__'