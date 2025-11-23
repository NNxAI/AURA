from rest_framework import serializers
from .models import SensorData, MaintenancePersonnel, AlertLog 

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


class AlertLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlertLog
        fields = '__all__'
        read_only_fields = ['timestamp']