from rest_framework import serializers
from .models import SensorData, MaintenancePersonnel 
from .models import TrainingFeedback 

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