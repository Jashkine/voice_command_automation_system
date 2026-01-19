"""
Intent Classification Module
Identifies the intent and entities from transcribed text
Uses LSTM/CNN neural networks for military command understanding
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
import json
import os
from sklearn.preprocessing import StandardScaler
import pickle


class IntentClassifier:
    """Base intent classifier for military commands"""
    
    def __init__(self, model_path: Optional[str] = None,
                 intent_config_path: Optional[str] = None):
        """
        Initialize intent classifier
        
        Args:
            model_path: Path to trained model
            intent_config_path: Path to intent configuration JSON
        """
        self.model_path = model_path
        self.intent_config = self._load_intent_config(intent_config_path)
        self.model = None
        
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
    
    def _load_intent_config(self, config_path: Optional[str]) -> Dict:
        """Load intent configuration"""
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                return json.load(f)
        
        # Default military command intents
        return {
            "DRONE_LAUNCH": {
                "keywords": ["launch", "start", "activate", "deploy", "drone"],
                "entities": ["drone_id", "location"],
                "priority": 1,
                "confirmation_required": True
            },
            "DRONE_LAND": {
                "keywords": ["land", "down", "stop", "abort", "return"],
                "entities": ["drone_id", "location"],
                "priority": 1,
                "confirmation_required": True
            },
            "CAMERA_ZOOM": {
                "keywords": ["zoom", "magnify", "focus", "enhance", "camera"],
                "entities": ["zoom_level", "sector"],
                "priority": 2,
                "confirmation_required": False
            },
            "CAMERA_PAN": {
                "keywords": ["pan", "rotate", "turn", "move", "scan"],
                "entities": ["direction", "angle", "sector"],
                "priority": 2,
                "confirmation_required": False
            },
            "THERMAL_MODE": {
                "keywords": ["thermal", "infrared", "heat", "night", "vision"],
                "entities": ["mode"],
                "priority": 2,
                "confirmation_required": False
            },
            "ALERT_ACTIVATE": {
                "keywords": ["alert", "alarm", "warning", "sound", "activate"],
                "entities": ["alert_type", "sector"],
                "priority": 3,
                "confirmation_required": True
            },
            "STATUS_REPORT": {
                "keywords": ["status", "report", "check", "confirm", "read"],
                "entities": ["system", "sector"],
                "priority": 2,
                "confirmation_required": False
            },
            "NAVIGATION": {
                "keywords": ["move", "go", "navigate", "travel", "proceed"],
                "entities": ["destination", "coordinates"],
                "priority": 2,
                "confirmation_required": False
            },
            "RECORD_START": {
                "keywords": ["record", "start recording", "capture", "log"],
                "entities": ["duration", "location"],
                "priority": 2,
                "confirmation_required": False
            },
            "RECORD_STOP": {
                "keywords": ["stop recording", "end record", "save", "done"],
                "entities": [],
                "priority": 2,
                "confirmation_required": False
            }
        }
    
    def classify_intent(self, text: str) -> Dict[str, any]:
        """
        Classify intent from transcribed text
        
        Args:
            text: Transcribed text from ASR
            
        Returns:
            Dictionary with intent, confidence, and entities
        """
        text_lower = text.lower()
        matched_intents = []
        
        # Score each intent based on keyword matches
        for intent_name, intent_config in self.intent_config.items():
            keywords = intent_config.get("keywords", [])
            
            # Count keyword matches
            keyword_matches = sum(1 for kw in keywords if kw in text_lower)
            
            if keyword_matches > 0:
                # Confidence based on keyword density
                confidence = (keyword_matches / len(keywords)) * 100
                matched_intents.append({
                    'intent': intent_name,
                    'confidence': confidence,
                    'matched_keywords': [kw for kw in keywords if kw in text_lower],
                    'priority': intent_config.get('priority', 3),
                    'confirmation_required': intent_config.get('confirmation_required', False)
                })
        
        # Sort by confidence and priority
        matched_intents.sort(key=lambda x: (-x['confidence'], -x['priority']))
        
        if matched_intents:
            top_intent = matched_intents[0]
            return {
                'primary_intent': top_intent['intent'],
                'confidence': top_intent['confidence'],
                'matched_keywords': top_intent['matched_keywords'],
                'confirmation_required': top_intent['confirmation_required'],
                'alternative_intents': matched_intents[1:],
                'entities': self.extract_entities(text, top_intent['intent'])
            }
        
        return {
            'primary_intent': 'UNKNOWN',
            'confidence': 0.0,
            'matched_keywords': [],
            'confirmation_required': False,
            'alternative_intents': [],
            'entities': {}
        }
    
    def extract_entities(self, text: str, intent: str) -> Dict[str, str]:
        """
        Extract entities from text based on intent
        
        Args:
            text: Transcribed text
            intent: Intent type
            
        Returns:
            Dictionary of extracted entities
        """
        entities = {}
        text_lower = text.lower()
        
        # Intent-specific entity extraction
        if intent == "DRONE_LAUNCH" or intent == "DRONE_LAND":
            # Extract drone ID
            if "drone" in text_lower:
                words = text.split()
                for i, word in enumerate(words):
                    if word.lower() == "drone" and i + 1 < len(words):
                        entities['drone_id'] = words[i + 1].upper()
            
            # Extract location keywords
            locations = ["sector", "area", "zone", "base", "outpost"]
            for loc in locations:
                if loc in text_lower:
                    entities['location'] = loc.upper()
        
        elif intent == "CAMERA_ZOOM":
            # Extract zoom level
            zoom_levels = {
                "one": "1x", "two": "2x", "three": "3x", "four": "4x",
                "five": "5x", "ten": "10x", "maximum": "MAX"
            }
            for level, value in zoom_levels.items():
                if level in text_lower:
                    entities['zoom_level'] = value
            
            # Extract sector
            if "sector" in text_lower:
                words = text.split()
                for i, word in enumerate(words):
                    if word.lower() == "sector" and i + 1 < len(words):
                        entities['sector'] = words[i + 1].upper()
        
        elif intent == "CAMERA_PAN":
            # Extract direction
            directions = ["north", "south", "east", "west", "left", "right", "up", "down"]
            for direction in directions:
                if direction in text_lower:
                    entities['direction'] = direction.upper()
        
        elif intent == "THERMAL_MODE":
            # Extract mode
            if "night" in text_lower or "night vision" in text_lower:
                entities['mode'] = "NIGHT_VISION"
            elif "thermal" in text_lower or "infrared" in text_lower:
                entities['mode'] = "THERMAL"
        
        elif intent == "STATUS_REPORT":
            # Extract system/sector
            systems = ["drone", "camera", "alert", "all"]
            for system in systems:
                if system in text_lower:
                    entities['system'] = system.upper()
        
        return entities
    
    def train_from_data(self, training_data: List[Dict]) -> None:
        """
        Train intent classifier from labeled data
        
        Args:
            training_data: List of dicts with 'text' and 'intent' keys
        """
        # Simple training: update keyword patterns from examples
        for sample in training_data:
            text = sample['text'].lower()
            intent = sample['intent']
            
            if intent in self.intent_config:
                # Extract words as potential keywords
                words = text.split()
                keywords = [w for w in words if len(w) > 3]  # Filter short words
                
                # Add new keywords if confidence is high
                current_keywords = self.intent_config[intent]['keywords']
                for kw in keywords:
                    if kw not in current_keywords:
                        current_keywords.append(kw)
    
    def load_model(self, model_path: str) -> None:
        """Load trained model from file"""
        if os.path.exists(model_path):
            with open(model_path, 'rb') as f:
                self.model = pickle.load(f)
    
    def save_model(self, model_path: str) -> None:
        """Save model to file"""
        with open(model_path, 'wb') as f:
            pickle.dump(self.model, f)


class NeuralIntentClassifier:
    """Neural network-based intent classifier (TensorFlow/Keras)"""
    
    def __init__(self, vocab_size: int = 1000, embedding_dim: int = 64,
                 max_length: int = 20, num_intents: int = 10):
        """
        Initialize neural intent classifier
        
        Args:
            vocab_size: Size of vocabulary
            embedding_dim: Embedding dimension
            max_length: Maximum sequence length
            num_intents: Number of intent classes
        """
        self.vocab_size = vocab_size
        self.embedding_dim = embedding_dim
        self.max_length = max_length
        self.num_intents = num_intents
        self.model = None
        self.tokenizer = None
        self.scaler = StandardScaler()
        
        self.intent_labels = [
            'DRONE_LAUNCH', 'DRONE_LAND', 'CAMERA_ZOOM', 'CAMERA_PAN',
            'THERMAL_MODE', 'ALERT_ACTIVATE', 'STATUS_REPORT',
            'NAVIGATION', 'RECORD_START', 'RECORD_STOP'
        ]
    
    def build_lstm_model(self):
        """Build LSTM model for intent classification"""
        try:
            import tensorflow as tf
            from tensorflow import keras
            from tensorflow.keras.layers import LSTM, Embedding, Dense, Dropout
            from tensorflow.keras.models import Sequential
            
            self.model = Sequential([
                Embedding(self.vocab_size, self.embedding_dim, 
                         input_length=self.max_length),
                LSTM(128, return_sequences=True, dropout=0.2),
                LSTM(64, dropout=0.2),
                Dense(32, activation='relu'),
                Dropout(0.2),
                Dense(self.num_intents, activation='softmax')
            ])
            
            self.model.compile(
                optimizer='adam',
                loss='categorical_crossentropy',
                metrics=['accuracy']
            )
            
            print("LSTM model built successfully")
        except ImportError:
            print("Warning: TensorFlow not installed. Install with: pip install tensorflow")
    
    def build_cnn_model(self):
        """Build CNN model for intent classification"""
        try:
            import tensorflow as tf
            from tensorflow import keras
            from tensorflow.keras.layers import Conv1D, MaxPooling1D, Embedding, Dense, Dropout, GlobalMaxPooling1D
            from tensorflow.keras.models import Sequential
            
            self.model = Sequential([
                Embedding(self.vocab_size, self.embedding_dim,
                         input_length=self.max_length),
                Conv1D(128, 5, activation='relu'),
                MaxPooling1D(5),
                Conv1D(64, 5, activation='relu'),
                GlobalMaxPooling1D(),
                Dense(32, activation='relu'),
                Dropout(0.2),
                Dense(self.num_intents, activation='softmax')
            ])
            
            self.model.compile(
                optimizer='adam',
                loss='categorical_crossentropy',
                metrics=['accuracy']
            )
            
            print("CNN model built successfully")
        except ImportError:
            print("Warning: TensorFlow not installed")
    
    def train(self, X_train: np.ndarray, y_train: np.ndarray,
             epochs: int = 20, batch_size: int = 32,
             validation_data: Optional[Tuple] = None):
        """Train the neural model"""
        if self.model is None:
            print("Error: Model not built. Call build_lstm_model() or build_cnn_model() first")
            return
        
        self.model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=batch_size,
            validation_data=validation_data,
            verbose=1
        )
    
    def predict(self, X: np.ndarray) -> List[Dict]:
        """Predict intent from input"""
        if self.model is None:
            return []
        
        predictions = self.model.predict(X)
        results = []
        
        for pred in predictions:
            top_idx = np.argmax(pred)
            confidence = pred[top_idx] * 100
            intent = self.intent_labels[top_idx] if top_idx < len(self.intent_labels) else "UNKNOWN"
            
            results.append({
                'intent': intent,
                'confidence': confidence,
                'probabilities': {self.intent_labels[i]: float(pred[i]) 
                                 for i in range(len(self.intent_labels))}
            })
        
        return results
    
    def save_model(self, model_path: str):
        """Save model to file"""
        if self.model:
            self.model.save(model_path)
    
    def load_model(self, model_path: str):
        """Load model from file"""
        try:
            import tensorflow as tf
            self.model = tf.keras.models.load_model(model_path)
        except ImportError:
            print("Warning: TensorFlow not available")


class EntityExtractor:
    """Extract entities (parameters) from commands"""
    
    def __init__(self, entity_patterns_path: Optional[str] = None):
        """
        Initialize entity extractor
        
        Args:
            entity_patterns_path: Path to entity patterns JSON
        """
        self.entity_patterns = self._load_entity_patterns(entity_patterns_path)
    
    def _load_entity_patterns(self, patterns_path: Optional[str]) -> Dict:
        """Load entity patterns"""
        if patterns_path and os.path.exists(patterns_path):
            with open(patterns_path, 'r') as f:
                return json.load(f)
        
        return {
            "drone_id": ["alpha", "bravo", "charlie", "delta", "echo"],
            "sector": ["sector", "area", "zone"],
            "direction": ["north", "south", "east", "west"],
            "zoom_level": ["1x", "2x", "5x", "10x"],
            "location": ["base", "outpost", "checkpoint", "perimeter"]
        }
    
    def extract(self, text: str, entity_types: List[str]) -> Dict[str, str]:
        """
        Extract entities from text
        
        Args:
            text: Input text
            entity_types: Types of entities to extract
            
        Returns:
            Dictionary of extracted entities
        """
        entities = {}
        text_lower = text.lower()
        
        for entity_type in entity_types:
            if entity_type in self.entity_patterns:
                patterns = self.entity_patterns[entity_type]
                for pattern in patterns:
                    if pattern in text_lower:
                        entities[entity_type] = pattern
                        break
        
        return entities


# Example usage
if __name__ == "__main__":
    classifier = IntentClassifier()
    
    # Example classification
    test_commands = [
        "Launch drone alpha",
        "Zoom camera to sector 5",
        "Thermal mode activated",
        "Status report for all systems"
    ]
    
    for cmd in test_commands:
        result = classifier.classify_intent(cmd)
        print(f"Command: {cmd}")
        print(f"Intent: {result['primary_intent']}, Confidence: {result['confidence']:.1f}%")
        print(f"Entities: {result['entities']}\n")
