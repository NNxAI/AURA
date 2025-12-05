from rest_framework import serializers
from .models import SensorData, MaintenancePersonnel, Alert, ChatMessage, NewFailureEvent, FailureEvent

class SensorDataInputSerializer(serializers.Serializer):
    current_intensity = serializers.FloatField(required=True)
    temperature_motor = serializers.FloatField(required=True)
    vibration_motor = serializers.FloatField(required=True)
    temperature_opposite = serializers.FloatField(required=True)
    vibration_opposite = serializers.FloatField(required=True)
    opening_flaps = serializers.FloatField(required=True)

class ReportDataSerializer(serializers.ModelSerializer):
    """Serializer pour les données du rapport PDF (frontend générera le PDF)"""
    class Meta:
        model = Alert
        fields = ['id', 'asset_id', 'timestamp', 'temperature', 'vibration', 
                  'severity', 'status', 'type_detail', 'ai_diagnosis', 
                  'technician_name', 'technician_role']

class PersonnelSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenancePersonnel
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

class NewFailureEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewFailureEvent
        fields = '__all__'


class FailureEventSerializer(serializers.ModelSerializer):
    """Serializer for historical failure events from Excel data"""
    class Meta:
        model = FailureEvent
        fields = '__all__'