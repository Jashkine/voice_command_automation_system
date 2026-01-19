"""
Audio Preprocessing Module for Voice Command Recognition
Handles noise reduction, feature extraction (MFCC, Spectrogram)
and normalization for robust ASR in high-noise military environments
"""

import numpy as np
import librosa
import scipy.signal as signal
from scipy.io import wavfile
import soundfile as sf
from typing import Tuple, List, Dict
import os


class AudioPreprocessor:
    """Preprocessing pipeline for military voice commands"""
    
    def __init__(self, sample_rate: int = 16000, n_mfcc: int = 13):
        """
        Initialize audio preprocessor
        
        Args:
            sample_rate: Target sample rate (16kHz standard for speech)
            n_mfcc: Number of MFCC coefficients
        """
        self.sample_rate = sample_rate
        self.n_mfcc = n_mfcc
        self.n_fft = 2048
        self.hop_length = 512
        
    def load_audio(self, audio_path: str, sr: int = None) -> np.ndarray:
        """
        Load audio file with resampling to standard rate
        
        Args:
            audio_path: Path to audio file
            sr: Target sample rate (uses self.sample_rate if None)
            
        Returns:
            Audio time series as numpy array
        """
        sr = sr or self.sample_rate
        audio, _ = librosa.load(audio_path, sr=sr)
        return audio
    
    def reduce_noise_spectral_subtraction(self, audio: np.ndarray, 
                                         noise_duration: float = 0.5) -> np.ndarray:
        """
        Reduce background noise using spectral subtraction
        Useful for military base environments (helicopter, generator noise)
        
        Args:
            audio: Input audio signal
            noise_duration: Duration of noise profile at start (seconds)
            
        Returns:
            Noise-reduced audio signal
        """
        # Extract noise profile from beginning
        noise_sample_count = int(noise_duration * self.sample_rate)
        noise_profile = audio[:noise_sample_count]
        
        # Compute STFT
        D = librosa.stft(audio, n_fft=self.n_fft, hop_length=self.hop_length)
        magnitude = np.abs(D)
        phase = np.angle(D)
        
        # Noise spectrum (average magnitude of noise)
        D_noise = librosa.stft(noise_profile, n_fft=self.n_fft, hop_length=self.hop_length)
        noise_spectrum = np.mean(np.abs(D_noise), axis=1, keepdims=True)
        
        # Spectral subtraction with over-subtraction factor
        alpha = 2.0  # Over-subtraction factor
        magnitude_denoised = np.maximum(magnitude - alpha * noise_spectrum, 0.1 * magnitude)
        
        # Reconstruct signal
        D_denoised = magnitude_denoised * np.exp(1j * phase)
        audio_denoised = librosa.istft(D_denoised, hop_length=self.hop_length)
        
        return audio_denoised
    
    def normalize_audio(self, audio: np.ndarray) -> np.ndarray:
        """
        Normalize audio to [-1, 1] range
        
        Args:
            audio: Input audio signal
            
        Returns:
            Normalized audio signal
        """
        max_val = np.max(np.abs(audio))
        if max_val > 0:
            audio = audio / max_val
        return audio
    
    def apply_voice_activity_detection(self, audio: np.ndarray, 
                                       threshold: float = 0.02) -> np.ndarray:
        """
        Simple Voice Activity Detection (VAD) using energy thresholding
        Removes silence at start and end
        
        Args:
            audio: Input audio signal
            threshold: Energy threshold for voice detection
            
        Returns:
            Audio with silence trimmed
        """
        # Trim leading/trailing silence using librosa
        audio_trimmed, _ = librosa.effects.trim(audio, top_db=int(-threshold * 100))
        return audio_trimmed
    
    def extract_mfcc_features(self, audio: np.ndarray, 
                             n_mfcc: int = None) -> np.ndarray:
        """
        Extract MFCC (Mel-Frequency Cepstral Coefficients)
        Standard features for speech recognition
        
        Args:
            audio: Input audio signal
            n_mfcc: Number of coefficients (uses self.n_mfcc if None)
            
        Returns:
            MFCC features (n_mfcc, time_steps)
        """
        n_mfcc = n_mfcc or self.n_mfcc
        mfcc = librosa.feature.mfcc(
            y=audio, 
            sr=self.sample_rate,
            n_mfcc=n_mfcc,
            n_fft=self.n_fft,
            hop_length=self.hop_length
        )
        
        # Add delta (velocity) features for better discrimination
        mfcc_delta = librosa.feature.delta(mfcc)
        
        # Concatenate MFCC and delta
        features = np.vstack([mfcc, mfcc_delta])
        
        return features
    
    def extract_spectrogram(self, audio: np.ndarray) -> np.ndarray:
        """
        Extract mel-spectrogram features
        
        Args:
            audio: Input audio signal
            
        Returns:
            Mel-spectrogram (n_mels, time_steps)
        """
        mel_spec = librosa.feature.melspectrogram(
            y=audio,
            sr=self.sample_rate,
            n_fft=self.n_fft,
            hop_length=self.hop_length,
            n_mels=128
        )
        
        # Convert to log scale
        log_mel_spec = librosa.power_to_db(mel_spec, ref=np.max)
        
        return log_mel_spec
    
    def extract_zero_crossing_rate(self, audio: np.ndarray) -> np.ndarray:
        """
        Extract Zero Crossing Rate (useful for distinguishing voiced/unvoiced)
        
        Args:
            audio: Input audio signal
            
        Returns:
            Zero crossing rate features
        """
        zcr = librosa.feature.zero_crossing_rate(audio, hop_length=self.hop_length)[0]
        return zcr
    
    def extract_spectral_centroid(self, audio: np.ndarray) -> np.ndarray:
        """
        Extract Spectral Centroid (brightness of sound)
        
        Args:
            audio: Input audio signal
            
        Returns:
            Spectral centroid features
        """
        sc = librosa.feature.spectral_centroid(
            y=audio, 
            sr=self.sample_rate,
            hop_length=self.hop_length
        )[0]
        return sc
    
    def preprocess_pipeline(self, audio_path: str, 
                           apply_noise_reduction: bool = True) -> Dict[str, np.ndarray]:
        """
        Complete preprocessing pipeline
        
        Args:
            audio_path: Path to audio file
            apply_noise_reduction: Whether to apply noise reduction
            
        Returns:
            Dictionary with all extracted features
        """
        # Load audio
        audio = self.load_audio(audio_path)
        
        # Noise reduction
        if apply_noise_reduction:
            audio = self.reduce_noise_spectral_subtraction(audio)
        
        # Normalize
        audio = self.normalize_audio(audio)
        
        # Voice activity detection
        audio = self.apply_voice_activity_detection(audio)
        
        # Extract features
        features = {
            'raw_audio': audio,
            'mfcc': self.extract_mfcc_features(audio),
            'spectrogram': self.extract_spectrogram(audio),
            'zcr': self.extract_zero_crossing_rate(audio),
            'spectral_centroid': self.extract_spectral_centroid(audio)
        }
        
        return features
    
    def pad_or_truncate(self, features: np.ndarray, target_length: int) -> np.ndarray:
        """
        Pad or truncate features to fixed length
        
        Args:
            features: Feature array
            target_length: Target time steps
            
        Returns:
            Padded/truncated features
        """
        if features.shape[1] < target_length:
            # Pad with zeros
            pad_width = ((0, 0), (0, target_length - features.shape[1]))
            features = np.pad(features, pad_width, mode='constant')
        elif features.shape[1] > target_length:
            # Truncate
            features = features[:, :target_length]
        
        return features
    
    def save_preprocessed_audio(self, audio: np.ndarray, output_path: str) -> None:
        """
        Save preprocessed audio to file
        
        Args:
            audio: Audio signal
            output_path: Output file path
        """
        sf.write(output_path, audio, self.sample_rate)
    
    def batch_preprocess(self, input_dir: str, output_dir: str) -> Dict[str, dict]:
        """
        Batch preprocess audio files from a directory
        
        Args:
            input_dir: Input directory with audio files
            output_dir: Output directory for processed features
            
        Returns:
            Dictionary with all processed features
        """
        os.makedirs(output_dir, exist_ok=True)
        all_features = {}
        
        for filename in os.listdir(input_dir):
            if filename.endswith(('.wav', '.mp3', '.flac')):
                audio_path = os.path.join(input_dir, filename)
                print(f"Processing: {filename}")
                
                features = self.preprocess_pipeline(audio_path)
                all_features[filename] = features
                
                # Save preprocessed audio
                output_path = os.path.join(output_dir, f"processed_{filename}")
                self.save_preprocessed_audio(features['raw_audio'], output_path)
        
        return all_features


# Example usage
if __name__ == "__main__":
    preprocessor = AudioPreprocessor(sample_rate=16000)
    
    # Example: Process a single audio file
    # features = preprocessor.preprocess_pipeline("command_audio.wav")
    # print(f"MFCC shape: {features['mfcc'].shape}")
    # print(f"Spectrogram shape: {features['spectrogram'].shape}")
