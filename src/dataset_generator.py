"""
Training Script for Intent Classification Models
Generates synthetic dataset and trains models
"""

import numpy as np
import json
import os
from typing import Tuple, List
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import pickle


class SyntheticDatasetGenerator:
    """Generate synthetic training data for military commands"""
    
    def __init__(self, seed: int = 42):
        """Initialize dataset generator"""
        np.random.seed(seed)
        self.seed = seed
    
    def generate_command_dataset(self, num_samples: int = 5000) -> Tuple[List[str], List[str]]:
        """
        Generate synthetic command dataset
        
        Args:
            num_samples: Number of samples to generate
            
        Returns:
            Tuple of (texts, labels)
        """
        
        # Command templates with variations
        command_templates = {
            'DRONE_LAUNCH': [
                "Launch drone {drone_id}",
                "Start drone {drone_id} operations",
                "Activate drone {drone_id}",
                "Deploy drone {drone_id} now",
                "{drone_id} drone launching",
            ],
            'DRONE_LAND': [
                "Land drone {drone_id}",
                "Bring drone {drone_id} down",
                "Stop drone {drone_id} and return",
                "Drone {drone_id} return to base",
                "Abort mission and land {drone_id}",
            ],
            'CAMERA_ZOOM': [
                "Zoom camera to {zoom_level}",
                "Increase zoom to {zoom_level}x",
                "Focus on sector {sector}",
                "Magnify view to {zoom_level}",
                "Camera zoom {zoom_level}",
            ],
            'CAMERA_PAN': [
                "Pan camera {direction}",
                "Rotate camera to {direction}",
                "Scan area to the {direction}",
                "Move camera {direction} sector",
                "Pan {direction} and report",
            ],
            'THERMAL_MODE': [
                "Switch to thermal mode",
                "Enable infrared vision",
                "Activate thermal camera",
                "Thermal mode on",
                "Night vision thermal",
            ],
            'ALERT_ACTIVATE': [
                "Sound perimeter alert",
                "Activate alarm system",
                "Emergency alert status {status}",
                "Sound alert sector {sector}",
                "Emergency alarm activate",
            ],
            'STATUS_REPORT': [
                "Status report for all systems",
                "Check drone {drone_id} status",
                "Report sector {sector} status",
                "System status update",
                "How is drone {drone_id}?",
            ],
            'NAVIGATION': [
                "Navigate to coordinates {coords}",
                "Move to waypoint {waypoint}",
                "Travel sector {sector}",
                "Go to location {location}",
                "Navigate drone to {coords}",
            ],
            'RECORD_START': [
                "Start recording",
                "Begin recording video",
                "Record current view",
                "Start capture",
                "Recording activated",
            ],
            'RECORD_STOP': [
                "Stop recording",
                "End recording",
                "Save recording",
                "Recording complete",
                "Stop capture",
            ]
        }
        
        # Variables for substitution
        drone_ids = ["alpha", "bravo", "charlie", "delta", "echo"]
        zoom_levels = ["1x", "2x", "5x", "10x", "max"]
        directions = ["north", "south", "east", "west", "left", "right"]
        sectors = ["1", "2", "3", "4", "5"]
        locations = ["base", "perimeter", "checkpoint", "outpost"]
        statuses = ["green", "yellow", "red", "active"]
        waypoints = ["alpha", "bravo", "checkpoint"]
        
        texts = []
        labels = []
        
        samples_per_class = num_samples // len(command_templates)
        
        for intent, templates in command_templates.items():
            for _ in range(samples_per_class):
                # Select random template
                template = np.random.choice(templates)
                
                # Substitute variables
                command = template
                if "{drone_id}" in command:
                    command = command.replace("{drone_id}", np.random.choice(drone_ids))
                if "{zoom_level}" in command:
                    command = command.replace("{zoom_level}", np.random.choice(zoom_levels))
                if "{direction}" in command:
                    command = command.replace("{direction}", np.random.choice(directions))
                if "{sector}" in command:
                    command = command.replace("{sector}", np.random.choice(sectors))
                if "{location}" in command:
                    command = command.replace("{location}", np.random.choice(locations))
                if "{status}" in command:
                    command = command.replace("{status}", np.random.choice(statuses))
                if "{coords}" in command:
                    command = command.replace("{coords}", f"({np.random.randint(0, 100)}, {np.random.randint(0, 100)})")
                if "{waypoint}" in command:
                    command = command.replace("{waypoint}", np.random.choice(waypoints))
                
                # Add noise (typos, variations)
                if np.random.random() < 0.1:  # 10% chance of variation
                    command = command.upper()
                
                texts.append(command)
                labels.append(intent)
        
        return texts, labels
    
    def generate_audio_features(self, num_samples: int = 5000) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate synthetic audio features (MFCC)
        
        Args:
            num_samples: Number of feature samples
            
        Returns:
            Tuple of (features, labels)
        """
        n_mfcc = 13
        n_delta = 13
        time_steps = 50
        num_classes = 10
        
        features = np.random.randn(num_samples, n_mfcc + n_delta, time_steps)
        labels = np.random.randint(0, num_classes, num_samples)
        
        return features, labels


class IntentClassifierTrainer:
    """Train intent classification models"""
    
    def __init__(self, output_dir: str = "./models"):
        """Initialize trainer"""
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def train_sklearn_classifier(self, texts: List[str], labels: List[str]):
        """
        Train scikit-learn classifier
        
        Args:
            texts: List of text samples
            labels: List of corresponding labels
        """
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.pipeline import Pipeline
        
        print("Training scikit-learn classifier...")
        
        # Create pipeline
        pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(max_features=1000, lowercase=True)),
            ('classifier', RandomForestClassifier(n_estimators=100, random_state=42))
        ])
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.2, random_state=42
        )
        
        # Train
        pipeline.fit(X_train, y_train)
        
        # Evaluate
        train_score = pipeline.score(X_train, y_train)
        test_score = pipeline.score(X_test, y_test)
        
        print(f"Training accuracy: {train_score:.4f}")
        print(f"Testing accuracy: {test_score:.4f}")
        
        # Save model
        model_path = os.path.join(self.output_dir, "intent_classifier_rf.pkl")
        with open(model_path, 'wb') as f:
            pickle.dump(pipeline, f)
        
        print(f"Model saved to {model_path}")
        
        return pipeline
    
    def train_neural_model(self, X_train: np.ndarray, y_train: np.ndarray,
                          X_val: np.ndarray, y_val: np.ndarray):
        """
        Train neural network classifier
        
        Args:
            X_train: Training features
            y_train: Training labels
            X_val: Validation features
            y_val: Validation labels
        """
        try:
            import tensorflow as tf
            from tensorflow import keras
            from tensorflow.keras.layers import Dense, LSTM, Dropout
            from tensorflow.keras.models import Sequential
            
            print("Training neural network classifier...")
            
            # Build model
            model = Sequential([
                LSTM(128, input_shape=(X_train.shape[1], X_train.shape[2]), return_sequences=True),
                Dropout(0.2),
                LSTM(64),
                Dropout(0.2),
                Dense(32, activation='relu'),
                Dense(10, activation='softmax')  # 10 intent classes
            ])
            
            model.compile(
                optimizer='adam',
                loss='sparse_categorical_crossentropy',
                metrics=['accuracy']
            )
            
            # Train
            history = model.fit(
                X_train, y_train,
                validation_data=(X_val, y_val),
                epochs=20,
                batch_size=32,
                verbose=1
            )
            
            # Save model
            model_path = os.path.join(self.output_dir, "intent_classifier_lstm.h5")
            model.save(model_path)
            print(f"Model saved to {model_path}")
            
            return model
            
        except ImportError:
            print("TensorFlow not installed. Skipping neural network training.")
            return None


class DatasetManager:
    """Manage dataset creation and storage"""
    
    def __init__(self, data_dir: str = "./data"):
        """Initialize dataset manager"""
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
    
    def save_dataset(self, texts: List[str], labels: List[str], 
                    dataset_name: str = "military_commands"):
        """
        Save dataset to files
        
        Args:
            texts: List of text samples
            labels: List of labels
            dataset_name: Name of dataset
        """
        # Save as JSON
        dataset = [{'text': text, 'intent': label} 
                  for text, label in zip(texts, labels)]
        
        json_path = os.path.join(self.data_dir, f"{dataset_name}.json")
        with open(json_path, 'w') as f:
            json.dump(dataset, f, indent=2)
        
        print(f"Dataset saved to {json_path}")
        
        # Save label distribution
        from collections import Counter
        label_counts = Counter(labels)
        
        distribution = {label: count for label, count in label_counts.items()}
        dist_path = os.path.join(self.data_dir, f"{dataset_name}_distribution.json")
        with open(dist_path, 'w') as f:
            json.dump(distribution, f, indent=2)
        
        print(f"Label distribution saved to {dist_path}")
    
    def load_dataset(self, dataset_name: str = "military_commands") -> Tuple[List[str], List[str]]:
        """
        Load dataset from files
        
        Args:
            dataset_name: Name of dataset
            
        Returns:
            Tuple of (texts, labels)
        """
        json_path = os.path.join(self.data_dir, f"{dataset_name}.json")
        
        if not os.path.exists(json_path):
            raise FileNotFoundError(f"Dataset not found: {json_path}")
        
        with open(json_path, 'r') as f:
            dataset = json.load(f)
        
        texts = [item['text'] for item in dataset]
        labels = [item['intent'] for item in dataset]
        
        return texts, labels


# Main training script
def main():
    """Main training pipeline"""
    
    print("=" * 60)
    print("Military Voice Command Intent Classifier - Training Pipeline")
    print("=" * 60)
    
    # Step 1: Generate synthetic dataset
    print("\n[Step 1] Generating synthetic training dataset...")
    generator = SyntheticDatasetGenerator()
    texts, labels = generator.generate_command_dataset(num_samples=5000)
    
    print(f"Generated {len(texts)} training samples")
    print(f"Number of intent classes: {len(set(labels))}")
    print(f"Classes: {set(labels)}")
    
    # Step 2: Save dataset
    print("\n[Step 2] Saving dataset...")
    dataset_manager = DatasetManager()
    dataset_manager.save_dataset(texts, labels)
    
    # Step 3: Train classifier
    print("\n[Step 3] Training intent classifier...")
    trainer = IntentClassifierTrainer()
    
    # Train sklearn model
    classifier = trainer.train_sklearn_classifier(texts, labels)
    
    # Step 4: Test predictions
    print("\n[Step 4] Testing classifier...")
    test_commands = [
        "Launch drone alpha",
        "Zoom camera to 5x",
        "Thermal mode on",
        "Status report",
        "Navigate to coordinates 50 100"
    ]
    
    for cmd in test_commands:
        prediction = classifier.predict([cmd])[0]
        confidence = classifier.predict_proba([cmd]).max()
        print(f"Command: '{cmd}'")
        print(f"  → Intent: {prediction}, Confidence: {confidence:.2%}\n")
    
    print("=" * 60)
    print("Training pipeline completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
