"""
Integrated Voice Controller
Main entry point combining ASR, Intent Classification, and Command Execution
"""

from typing import Dict, Optional, List
from src.audio_preprocessing import AudioPreprocessor
from src.asr_engine import MilitaryCommandASR, HybridASR
from src.intent_classifier import IntentClassifier, EntityExtractor
from src.command_executor import CommandExecutor
import json
import logging


class VoiceCommandController:
    """Main voice command automation system"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize voice command controller
        
        Args:
            config_path: Path to configuration JSON file
        """
        self.config = self._load_config(config_path)
        
        # Initialize components
        self.preprocessor = AudioPreprocessor(
            sample_rate=self.config['audio']['sample_rate'],
            n_mfcc=self.config['audio']['n_mfcc']
        )
        
        self.asr = MilitaryCommandASR(
            hybrid_asr=HybridASR()
        )
        
        self.intent_classifier = IntentClassifier()
        self.entity_extractor = EntityExtractor()
        self.command_executor = CommandExecutor()
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def _load_config(self, config_path: Optional[str]) -> Dict:
        """Load configuration"""
        if config_path:
            with open(config_path, 'r') as f:
                return json.load(f)
        
        # Default configuration
        return {
            'audio': {
                'sample_rate': 16000,
                'n_mfcc': 13
            },
            'asr': {
                'backend': 'hybrid',
                'language': 'en-US'
            },
            'intent': {
                'confidence_threshold': 60.0
            },
            'execution': {
                'require_confirmation': True,
                'log_commands': True
            }
        }
    
    def process_voice_command(self, audio_path: str) -> Dict:
        """
        Process complete voice command pipeline
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Dictionary with complete processing result
        """
        self.logger.info(f"Processing voice command: {audio_path}")
        
        try:
            # Step 1: Audio preprocessing
            self.logger.info("Step 1: Audio preprocessing...")
            features = self.preprocessor.preprocess_pipeline(audio_path)
            
            # Step 2: Speech recognition
            self.logger.info("Step 2: Speech-to-text conversion...")
            asr_result = self.asr.transcribe(audio_path)
            transcript = asr_result['transcript']
            asr_confidence = asr_result['confidence']
            
            self.logger.info(f"Transcribed: '{transcript}' (Confidence: {asr_confidence:.1f}%)")
            
            # Step 3: Intent classification
            self.logger.info("Step 3: Intent classification...")
            intent_result = self.intent_classifier.classify_intent(transcript)
            
            self.logger.info(f"Intent: {intent_result['primary_intent']} "
                           f"(Confidence: {intent_result['confidence']:.1f}%)")
            
            # Step 4: Command execution
            self.logger.info("Step 4: Executing command...")
            execution_result = self.command_executor.execute_intent(intent_result)
            
            # Compile complete result
            complete_result = {
                'audio_path': audio_path,
                'preprocessing': {
                    'mfcc_shape': features['mfcc'].shape,
                    'spectrogram_shape': features['spectrogram'].shape,
                    'noise_reduced': True
                },
                'asr': {
                    'transcript': transcript,
                    'confidence': asr_confidence,
                    'recognized_commands': asr_result['recognized_commands']
                },
                'intent_classification': {
                    'primary_intent': intent_result['primary_intent'],
                    'confidence': intent_result['confidence'],
                    'entities': intent_result['entities'],
                    'alternative_intents': intent_result['alternative_intents']
                },
                'execution': execution_result,
                'success': execution_result.get('status') == 'COMPLETED'
            }
            
            self.logger.info(f"Command processing complete. Status: {execution_result.get('status')}")
            return complete_result
            
        except Exception as e:
            self.logger.error(f"Error processing voice command: {e}")
            return {
                'error': str(e),
                'success': False
            }
    
    def process_batch(self, audio_paths: List[str]) -> List[Dict]:
        """
        Process multiple voice commands
        
        Args:
            audio_paths: List of audio file paths
            
        Returns:
            List of processing results
        """
        results = []
        for audio_path in audio_paths:
            result = self.process_voice_command(audio_path)
            results.append(result)
        return results
    
    def handle_confirmation(self, command_id: str, confirmed: bool = True) -> Dict:
        """
        Handle user confirmation for pending commands
        
        Args:
            command_id: ID of pending command
            confirmed: Whether user confirmed or cancelled
            
        Returns:
            Execution result
        """
        if confirmed:
            self.logger.info(f"Confirming command: {command_id}")
            return self.command_executor.confirm_command(command_id)
        else:
            self.logger.info(f"Cancelling command: {command_id}")
            success = self.command_executor.cancel_pending_command(command_id)
            return {
                'status': 'CANCELLED',
                'success': success
            }
    
    def get_system_status(self) -> Dict:
        """Get status of all controlled systems"""
        self.logger.info("Fetching system status...")
        return self.command_executor.get_system_status()
    
    def interactive_mode(self):
        """
        Run in interactive mode for real-time voice command processing
        """
        self.logger.info("Entering interactive mode. Say 'exit' to quit.")
        
        while True:
            try:
                audio_file = input("Enter audio file path (or 'exit'): ").strip()
                
                if audio_file.lower() == 'exit':
                    self.logger.info("Exiting interactive mode")
                    break
                
                result = self.process_voice_command(audio_file)
                print(json.dumps(result, indent=2))
                
            except KeyboardInterrupt:
                self.logger.info("Interrupted by user")
                break
            except Exception as e:
                self.logger.error(f"Error: {e}")


# Example usage
if __name__ == "__main__":
    controller = VoiceCommandController()
    
    # For demonstration, print system info
    print("Voice Command Automation System Initialized")
    print(f"Configuration: {json.dumps(controller.config, indent=2)}")
    
    # Uncomment to run interactive mode
    # controller.interactive_mode()
