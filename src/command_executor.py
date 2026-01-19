"""
Command Execution Engine
Routes classified intents to appropriate system actions
Handles safety checks, logging, and confirmation protocols
Critical for military defense operations
"""

import json
import logging
from datetime import datetime
from typing import Dict, Callable, Optional, Any, List
from abc import ABC, abstractmethod
from enum import Enum
import os


class CommandPriority(Enum):
    """Command priority levels"""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4


class CommandStatus(Enum):
    """Command execution status"""
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    EXECUTING = "EXECUTING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class SystemInterface(ABC):
    """Abstract interface for system control"""
    
    @abstractmethod
    def execute(self, command: str, parameters: Dict) -> bool:
        """Execute system command"""
        pass
    
    @abstractmethod
    def get_status(self) -> str:
        """Get system status"""
        pass


class DroneController(SystemInterface):
    """Interface for drone control system"""
    
    def __init__(self, drone_id: str = "ALPHA"):
        self.drone_id = drone_id
        self.status = "IDLE"
        self.altitude = 0
        self.battery = 100
    
    def execute(self, command: str, parameters: Dict) -> bool:
        """Execute drone command"""
        try:
            if command == "LAUNCH":
                self.status = "LAUNCHING"
                self.altitude = 0
                return self._launch_drone()
            elif command == "LAND":
                self.status = "LANDING"
                return self._land_drone()
            elif command == "ALTITUDE":
                altitude = int(parameters.get('altitude', 0))
                return self._set_altitude(altitude)
            elif command == "NAVIGATE":
                coordinates = parameters.get('coordinates', {})
                return self._navigate(coordinates)
            else:
                return False
        except Exception as e:
            logging.error(f"Drone command failed: {e}")
            return False
    
    def _launch_drone(self) -> bool:
        """Launch drone"""
        logging.info(f"Drone {self.drone_id}: Launching from base")
        self.status = "AIRBORNE"
        self.altitude = 10
        return True
    
    def _land_drone(self) -> bool:
        """Land drone"""
        logging.info(f"Drone {self.drone_id}: Initiating landing sequence")
        self.status = "LANDING"
        self.altitude = 0
        self.status = "IDLE"
        return True
    
    def _set_altitude(self, altitude: int) -> bool:
        """Set drone altitude"""
        if self.status == "AIRBORNE":
            self.altitude = min(altitude, 120)  # Max 120m
            logging.info(f"Drone {self.drone_id}: Altitude adjusted to {self.altitude}m")
            return True
        return False
    
    def _navigate(self, coordinates: Dict) -> bool:
        """Navigate drone to coordinates"""
        if self.status == "AIRBORNE":
            logging.info(f"Drone {self.drone_id}: Navigating to {coordinates}")
            return True
        return False
    
    def get_status(self) -> str:
        """Get drone status"""
        return json.dumps({
            'drone_id': self.drone_id,
            'status': self.status,
            'altitude': self.altitude,
            'battery': self.battery
        })


class CameraController(SystemInterface):
    """Interface for camera control system"""
    
    def __init__(self, camera_id: str = "MAIN"):
        self.camera_id = camera_id
        self.status = "IDLE"
        self.zoom = 1.0
        self.pan_angle = 0
        self.tilt_angle = 0
        self.mode = "VISIBLE"
    
    def execute(self, command: str, parameters: Dict) -> bool:
        """Execute camera command"""
        try:
            if command == "ZOOM":
                zoom_level = parameters.get('zoom_level', 1.0)
                return self._zoom(zoom_level)
            elif command == "PAN":
                angle = parameters.get('angle', 0)
                return self._pan(angle)
            elif command == "TILT":
                angle = parameters.get('angle', 0)
                return self._tilt(angle)
            elif command == "SET_MODE":
                mode = parameters.get('mode', 'VISIBLE')
                return self._set_mode(mode)
            elif command == "RECORD":
                return self._start_recording()
            elif command == "STOP_RECORDING":
                return self._stop_recording()
            else:
                return False
        except Exception as e:
            logging.error(f"Camera command failed: {e}")
            return False
    
    def _zoom(self, zoom_level: float) -> bool:
        """Adjust zoom level"""
        self.zoom = max(1.0, min(zoom_level, 10.0))  # 1x to 10x
        logging.info(f"Camera {self.camera_id}: Zoom adjusted to {self.zoom}x")
        return True
    
    def _pan(self, angle: int) -> bool:
        """Pan camera"""
        self.pan_angle = angle % 360
        logging.info(f"Camera {self.camera_id}: Panned to {self.pan_angle}°")
        return True
    
    def _tilt(self, angle: int) -> bool:
        """Tilt camera"""
        self.tilt_angle = max(-90, min(angle, 90))
        logging.info(f"Camera {self.camera_id}: Tilted to {self.tilt_angle}°")
        return True
    
    def _set_mode(self, mode: str) -> bool:
        """Set camera mode"""
        valid_modes = ["VISIBLE", "THERMAL", "INFRARED", "NIGHT_VISION"]
        if mode in valid_modes:
            self.mode = mode
            logging.info(f"Camera {self.camera_id}: Mode changed to {mode}")
            return True
        return False
    
    def _start_recording(self) -> bool:
        """Start recording"""
        logging.info(f"Camera {self.camera_id}: Recording started")
        self.status = "RECORDING"
        return True
    
    def _stop_recording(self) -> bool:
        """Stop recording"""
        logging.info(f"Camera {self.camera_id}: Recording stopped")
        self.status = "IDLE"
        return True
    
    def get_status(self) -> str:
        """Get camera status"""
        return json.dumps({
            'camera_id': self.camera_id,
            'status': self.status,
            'zoom': self.zoom,
            'pan_angle': self.pan_angle,
            'tilt_angle': self.tilt_angle,
            'mode': self.mode
        })


class AlertSystem(SystemInterface):
    """Interface for alert/alarm system"""
    
    def __init__(self):
        self.status = "IDLE"
        self.alert_active = False
        self.alert_type = None
    
    def execute(self, command: str, parameters: Dict) -> bool:
        """Execute alert command"""
        try:
            if command == "ACTIVATE":
                alert_type = parameters.get('alert_type', 'GENERAL')
                return self._activate_alert(alert_type)
            elif command == "DEACTIVATE":
                return self._deactivate_alert()
            else:
                return False
        except Exception as e:
            logging.error(f"Alert command failed: {e}")
            return False
    
    def _activate_alert(self, alert_type: str) -> bool:
        """Activate alert"""
        valid_types = ["GENERAL", "INTRUSION", "PERIMETER", "EMERGENCY"]
        if alert_type in valid_types:
            self.alert_active = True
            self.alert_type = alert_type
            self.status = "ACTIVE"
            logging.critical(f"ALERT ACTIVATED: {alert_type}")
            return True
        return False
    
    def _deactivate_alert(self) -> bool:
        """Deactivate alert"""
        self.alert_active = False
        self.alert_type = None
        self.status = "IDLE"
        logging.info("Alert deactivated")
        return True
    
    def get_status(self) -> str:
        """Get alert status"""
        return json.dumps({
            'status': self.status,
            'alert_active': self.alert_active,
            'alert_type': self.alert_type
        })


class CommandExecutor:
    """Main command execution engine with safety checks"""
    
    def __init__(self, log_dir: str = "./logs"):
        """
        Initialize command executor
        
        Args:
            log_dir: Directory for command logs
        """
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        # Setup logging
        self._setup_logging()
        
        # System interfaces
        self.systems = {
            'drone': DroneController(),
            'camera': CameraController(),
            'alert': AlertSystem()
        }
        
        # Command registry
        self.command_registry = self._build_command_registry()
        
        # Pending confirmations
        self.pending_confirmations: Dict[str, Dict] = {}
    
    def _setup_logging(self):
        """Setup command logging"""
        log_file = os.path.join(self.log_dir, 
                               f"commands_{datetime.now().strftime('%Y%m%d')}.log")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
    
    def _build_command_registry(self) -> Dict:
        """Build intent to command mapping"""
        return {
            'DRONE_LAUNCH': {
                'system': 'drone',
                'command': 'LAUNCH',
                'priority': CommandPriority.HIGH,
                'requires_confirmation': True
            },
            'DRONE_LAND': {
                'system': 'drone',
                'command': 'LAND',
                'priority': CommandPriority.HIGH,
                'requires_confirmation': True
            },
            'CAMERA_ZOOM': {
                'system': 'camera',
                'command': 'ZOOM',
                'priority': CommandPriority.NORMAL,
                'requires_confirmation': False
            },
            'CAMERA_PAN': {
                'system': 'camera',
                'command': 'PAN',
                'priority': CommandPriority.NORMAL,
                'requires_confirmation': False
            },
            'THERMAL_MODE': {
                'system': 'camera',
                'command': 'SET_MODE',
                'priority': CommandPriority.NORMAL,
                'requires_confirmation': False
            },
            'ALERT_ACTIVATE': {
                'system': 'alert',
                'command': 'ACTIVATE',
                'priority': CommandPriority.CRITICAL,
                'requires_confirmation': True
            },
            'STATUS_REPORT': {
                'system': None,
                'command': 'STATUS',
                'priority': CommandPriority.LOW,
                'requires_confirmation': False
            },
            'NAVIGATION': {
                'system': 'drone',
                'command': 'NAVIGATE',
                'priority': CommandPriority.HIGH,
                'requires_confirmation': True
            },
            'RECORD_START': {
                'system': 'camera',
                'command': 'RECORD',
                'priority': CommandPriority.NORMAL,
                'requires_confirmation': False
            },
            'RECORD_STOP': {
                'system': 'camera',
                'command': 'STOP_RECORDING',
                'priority': CommandPriority.NORMAL,
                'requires_confirmation': False
            }
        }
    
    def execute_intent(self, intent_result: Dict) -> Dict[str, Any]:
        """
        Execute command based on classified intent
        
        Args:
            intent_result: Result from intent classifier with intent, 
                          confidence, entities
            
        Returns:
            Execution result with status and details
        """
        intent = intent_result.get('primary_intent')
        confidence = intent_result.get('confidence')
        entities = intent_result.get('entities', {})
        
        logging.info(f"Intent: {intent}, Confidence: {confidence:.1f}%")
        
        # Check if intent is recognized
        if intent not in self.command_registry:
            return {
                'status': CommandStatus.FAILED.value,
                'error': f'Unknown intent: {intent}',
                'intent': intent
            }
        
        # Check confidence threshold
        if confidence < 60.0:
            return {
                'status': CommandStatus.PENDING.value,
                'message': f'Low confidence ({confidence:.1f}%). Awaiting confirmation.',
                'intent': intent,
                'requires_confirmation': True
            }
        
        # Route to appropriate system
        command_config = self.command_registry[intent]
        
        if intent == 'STATUS_REPORT':
            return self._handle_status_report()
        
        # Check if confirmation required
        if command_config['requires_confirmation']:
            command_id = self._create_pending_command(intent, entities, command_config)
            return {
                'status': CommandStatus.PENDING.value,
                'message': f'Command pending confirmation. Say "confirm" to proceed.',
                'command_id': command_id,
                'intent': intent
            }
        
        # Execute immediately
        return self._execute_command(command_config, entities)
    
    def _create_pending_command(self, intent: str, entities: Dict, 
                               command_config: Dict) -> str:
        """Create a pending command awaiting confirmation"""
        command_id = f"{intent}_{datetime.now().timestamp()}"
        self.pending_confirmations[command_id] = {
            'intent': intent,
            'entities': entities,
            'config': command_config,
            'created_at': datetime.now()
        }
        logging.warning(f"Pending confirmation: {command_id}")
        return command_id
    
    def confirm_command(self, command_id: str) -> Dict[str, Any]:
        """Confirm and execute a pending command"""
        if command_id not in self.pending_confirmations:
            return {
                'status': CommandStatus.FAILED.value,
                'error': f'Unknown command ID: {command_id}'
            }
        
        pending = self.pending_confirmations.pop(command_id)
        return self._execute_command(pending['config'], pending['entities'])
    
    def _execute_command(self, command_config: Dict, 
                        entities: Dict) -> Dict[str, Any]:
        """Execute command on target system"""
        system_name = command_config['system']
        command = command_config['command']
        
        if system_name not in self.systems:
            return {
                'status': CommandStatus.FAILED.value,
                'error': f'Unknown system: {system_name}'
            }
        
        system = self.systems[system_name]
        
        try:
            success = system.execute(command, entities)
            
            if success:
                logging.info(f"Command executed successfully: {command}")
                return {
                    'status': CommandStatus.COMPLETED.value,
                    'system': system_name,
                    'command': command,
                    'system_status': system.get_status()
                }
            else:
                logging.error(f"Command execution failed: {command}")
                return {
                    'status': CommandStatus.FAILED.value,
                    'system': system_name,
                    'command': command
                }
        except Exception as e:
            logging.error(f"Exception during execution: {e}")
            return {
                'status': CommandStatus.FAILED.value,
                'error': str(e)
            }
    
    def _handle_status_report(self) -> Dict[str, Any]:
        """Handle status report request"""
        status_report = {}
        for system_name, system in self.systems.items():
            status_report[system_name] = json.loads(system.get_status())
        
        logging.info("Status report generated")
        return {
            'status': CommandStatus.COMPLETED.value,
            'systems_status': status_report
        }
    
    def cancel_pending_command(self, command_id: str) -> bool:
        """Cancel a pending command"""
        if command_id in self.pending_confirmations:
            del self.pending_confirmations[command_id]
            logging.info(f"Command cancelled: {command_id}")
            return True
        return False
    
    def get_system_status(self, system_name: str = None) -> Dict[str, Any]:
        """Get status of specific system or all systems"""
        if system_name and system_name in self.systems:
            return {system_name: json.loads(self.systems[system_name].get_status())}
        
        return {name: json.loads(sys.get_status()) 
                for name, sys in self.systems.items()}


# Example usage
if __name__ == "__main__":
    executor = CommandExecutor()
    
    # Example intent result from classifier
    intent_result = {
        'primary_intent': 'DRONE_LAUNCH',
        'confidence': 95.0,
        'entities': {'drone_id': 'ALPHA'},
        'confirmation_required': True
    }
    
    # Execute intent
    result = executor.execute_intent(intent_result)
    print(json.dumps(result, indent=2))
