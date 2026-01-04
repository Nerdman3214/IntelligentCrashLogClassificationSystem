"""
Semantic feature extraction using spaCy.

Extracts semantic embeddings and entities from crash logs.
"""

from typing import List, Optional
import numpy as np
import structlog

try:
    import spacy
    from spacy.language import Language
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False

from parser.crash_parser import ParsedLog

logger = structlog.get_logger(__name__)


class SemanticFeatureExtractor:
    """Extract semantic features using NLP."""
    
    def __init__(self, model_name: str = "en_core_web_sm"):
        """
        Initialize semantic feature extractor.
        
        Args:
            model_name: spaCy model name
        """
        self.model_name = model_name
        self.nlp: Optional[Language] = None
        
        if SPACY_AVAILABLE:
            try:
                self.nlp = spacy.load(model_name)
                logger.info("spaCy model loaded", model=model_name)
            except Exception as e:
                logger.warning("Failed to load spaCy model", 
                             model=model_name, error=str(e))
        else:
            logger.warning("spaCy not available, semantic features disabled")
    
    def extract_embeddings(self, logs: List[ParsedLog]) -> np.ndarray:
        """
        Extract semantic embeddings from logs.
        
        Args:
            logs: List of ParsedLog objects
            
        Returns:
            Embedding matrix (n_samples, embedding_dim)
        """
        if not self.nlp or not logs:
            # Return zero embeddings if spaCy unavailable
            dim = 96  # Default spaCy sm model dimension
            return np.zeros((len(logs), dim))
        
        try:
            embeddings = []
            
            for log in logs:
                text = self._prepare_text(log)
                doc = self.nlp(text)
                
                # Use document-level embedding
                if doc.has_vector:
                    embeddings.append(doc.vector)
                else:
                    embeddings.append(np.zeros(self.nlp.vocab.vectors_length))
            
            logger.info("Semantic embeddings extracted",
                       n_samples=len(embeddings),
                       dim=self.nlp.vocab.vectors_length)
            
            return np.array(embeddings)
            
        except Exception as e:
            logger.error("Embedding extraction failed", error=str(e))
            dim = self.nlp.vocab.vectors_length if self.nlp else 96
            return np.zeros((len(logs), dim))
    
    def extract_entities(self, log: ParsedLog) -> List[str]:
        """
        Extract named entities from log.
        
        Args:
            log: ParsedLog object
            
        Returns:
            List of entity texts
        """
        if not self.nlp:
            return []
        
        try:
            text = self._prepare_text(log)
            doc = self.nlp(text)
            return [ent.text for ent in doc.ents]
        except Exception as e:
            logger.error("Entity extraction failed", error=str(e))
            return []
    
    def _prepare_text(self, log: ParsedLog) -> str:
        """Prepare text for NLP processing."""
        parts = []
        
        if log.error_type:
            parts.append(log.error_type)
        
        if log.error_message:
            parts.append(log.error_message)
        
        # Limit text length for performance
        text = ' '.join(parts) if parts else log.raw_text
        return text[:1000]
