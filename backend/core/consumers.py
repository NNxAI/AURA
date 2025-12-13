import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import SensorData

class SensorDataConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time sensor data streaming.
    Clients connect to ws://localhost:8000/ws/sensors/
    """
    
    async def connect(self):
        # Join the sensor data group
        self.room_group_name = 'sensor_stream'
        
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send initial connection confirmation
        await self.send(text_data=json.dumps({
            'type': 'connection',
            'message': 'Connected to AURA sensor stream'
        }))
    
    async def disconnect(self, close_code):
        # Leave the sensor data group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    
    async def receive(self, text_data):
        """Handle messages from WebSocket (if needed for client requests)"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type', '')
            
            if message_type == 'ping':
                await self.send(text_data=json.dumps({
                    'type': 'pong',
                    'timestamp': data.get('timestamp')
                }))
        except json.JSONDecodeError:
            pass
    
    async def sensor_update(self, event):
        """
        Handler for sensor.update events sent from the group.
        This is called when a new sensor reading is broadcast.
        """
        # Send the sensor data to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'sensor_data',
            'data': event['data']
        }))
    
    async def prediction_update(self, event):
        """
        Handler for prediction updates from the AI model.
        """
        await self.send(text_data=json.dumps({
            'type': 'prediction',
            'data': event['data']
        }))
