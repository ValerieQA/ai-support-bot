#!/usr/bin/env python3
"""
Knowledge Base Handler for Peruquois Support Bot
"""

import json
import re
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    """Search result from knowledge base"""
    content: str
    confidence: float
    source: str
    category: str
    template_id: Optional[str] = None
    variables: Optional[Dict[str, str]] = None

class KnowledgeBase:
    """Knowledge base handler for support bot"""
    
    def __init__(self, knowledge_base_path: str):
        """Initialize knowledge base"""
        self.kb_path = Path(knowledge_base_path)
        self.kb_data = {}
        self.templates = {}
        self.content_faq = []
        self.support_qa = []
        self.search_index = {}
        
        self.load_knowledge_base()
        self._build_search_index()
    
    def load_knowledge_base(self) -> bool:
        """Load knowledge base from JSON file"""
        try:
            logger.info(f"Loading knowledge base from {self.kb_path}")
            
            with open(self.kb_path, 'r', encoding='utf-8') as f:
                self.kb_data = json.load(f)
            
            # Extract components
            self.templates = {
                t['id']: t for t in self.kb_data.get('email_templates', {}).get('templates', [])
            }
            self.content_faq = self.kb_data.get('content_faq', [])
            self.support_qa = self.kb_data.get('support_qa', [])
            
            logger.info(f"✅ Loaded knowledge base: {len(self.templates)} templates, "
                       f"{len(self.content_faq)} FAQ, {len(self.support_qa)} Q&A")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to load knowledge base: {e}")
            return False
    
    def _build_search_index(self):
        """Build search index for faster lookups"""
        logger.info("Building search index...")
        
        # Index templates by keywords
        for template_id, template in self.templates.items():
            keywords = self._extract_keywords(template.get('subject', '') + ' ' + 
                                            template.get('content', '') + ' ' +
                                            template.get('use_case', ''))
            self.search_index[template_id] = {
                'keywords': keywords,
                'type': 'template',
                'category': template.get('category', 'general')
            }
        
        # Index FAQ
        for i, faq in enumerate(self.content_faq):
            faq_id = f"faq_{i}"
            keywords = self._extract_keywords(faq.get('question', '') + ' ' + 
                                            faq.get('answer', ''))
            self.search_index[faq_id] = {
                'keywords': keywords,
                'type': 'faq',
                'category': faq.get('category', 'general'),
                'data': faq
            }
        
        # Index support Q&A
        for i, qa in enumerate(self.support_qa):
            qa_id = f"qa_{i}"
            keywords = self._extract_keywords(qa.get('question', '') + ' ' + 
                                            qa.get('answer', ''))
            self.search_index[qa_id] = {
                'keywords': keywords,
                'type': 'qa',
                'category': qa.get('category', 'general'),
                'data': qa
            }
        
        logger.info(f"✅ Built search index with {len(self.search_index)} entries")
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text"""
        # Clean and normalize text
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = text.split()
        
        # Filter out common words and short words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                     'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 
                     'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
                     'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'}
        
        keywords = [word for word in words if len(word) > 2 and word not in stop_words]
        return list(set(keywords))  # Remove duplicates
    
    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """Search knowledge base for relevant information"""
        logger.info(f"Searching knowledge base for: '{query}'")
        
        query_keywords = self._extract_keywords(query)
        results = []
        
        # Search all indexed items
        for item_id, item_data in self.search_index.items():
            score = self._calculate_similarity(query_keywords, item_data['keywords'])
            
            if score > 0.1:  # Minimum threshold
                if item_data['type'] == 'template':
                    template = self.templates[item_id]
                    result = SearchResult(
                        content=template.get('content', ''),
                        confidence=score,
                        source='email_template',
                        category=template.get('category', 'general'),
                        template_id=item_id,
                        variables=template.get('variables', [])
                    )
                    results.append(result)
                
                elif item_data['type'] in ['faq', 'qa']:
                    data = item_data['data']
                    result = SearchResult(
                        content=data.get('answer', ''),
                        confidence=score,
                        source=item_data['type'],
                        category=data.get('category', 'general')
                    )
                    results.append(result)
        
        # Sort by confidence and return top results
        results.sort(key=lambda x: x.confidence, reverse=True)
        
        logger.info(f"Found {len(results)} results, returning top {max_results}")
        return results[:max_results]
    
    def _calculate_similarity(self, query_keywords: List[str], item_keywords: List[str]) -> float:
        """Calculate similarity between query and item keywords"""
        if not query_keywords or not item_keywords:
            return 0.0
        
        # Calculate Jaccard similarity
        query_set = set(query_keywords)
        item_set = set(item_keywords)
        
        intersection = len(query_set & item_set)
        union = len(query_set | item_set)
        
        if union == 0:
            return 0.0
        
        jaccard = intersection / union
        
        # Boost score for exact matches
        exact_matches = sum(1 for word in query_keywords if word in item_keywords)
        exact_boost = exact_matches / len(query_keywords) * 0.3
        
        return min(jaccard + exact_boost, 1.0)
    
    def get_template(self, template_id: str) -> Optional[Dict[str, Any]]:
        """Get specific template by ID"""
        return self.templates.get(template_id)
    
    def get_template_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all templates in a category"""
        return [template for template in self.templates.values() 
                if template.get('category') == category]
    
    def format_template_response(self, template: Dict[str, Any], variables: Dict[str, str] = None) -> str:
        """Format template with variables"""
        content = template.get('content', '')
        signature = template.get('signature', '--\nLove,\nPeruquois')
        
        # Replace variables if provided
        if variables:
            for var_name, var_value in variables.items():
                placeholder = f"{{{var_name}}}"
                content = content.replace(placeholder, var_value)
        
        # Combine content and signature
        full_response = f"{content}\n\n{signature}"
        
        return full_response
    
    def get_categories(self) -> List[str]:
        """Get all available categories"""
        categories = set()
        
        # From templates
        for template in self.templates.values():
            categories.add(template.get('category', 'general'))
        
        # From FAQ
        for faq in self.content_faq:
            categories.add(faq.get('category', 'general'))
        
        # From Q&A
        for qa in self.support_qa:
            categories.add(qa.get('category', 'general'))
        
        return sorted(list(categories))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get knowledge base statistics"""
        return {
            'total_templates': len(self.templates),
            'total_faq': len(self.content_faq),
            'total_qa': len(self.support_qa),
            'total_entries': len(self.templates) + len(self.content_faq) + len(self.support_qa),
            'categories': self.get_categories(),
            'search_index_size': len(self.search_index)
        }

# Example usage and testing
if __name__ == "__main__":
    # Test the knowledge base
    kb = KnowledgeBase('/home/ubuntu/unified_english_knowledge_base.json')
    
    # Test searches
    test_queries = [
        "I can't access my course",
        "Payment problem",
        "Facebook login not working",
        "How much does it cost",
        "Refund request"
    ]
    
    print("🧪 Testing Knowledge Base Search")
    print("=" * 50)
    
    for query in test_queries:
        print(f"\n🔍 Query: '{query}'")
        results = kb.search(query, max_results=3)
        
        if results:
            for i, result in enumerate(results, 1):
                print(f"  {i}. [{result.source}] Confidence: {result.confidence:.2f}")
                print(f"     Category: {result.category}")
                print(f"     Content: {result.content[:100]}...")
        else:
            print("  No results found")
    
    # Print stats
    print(f"\n📊 Knowledge Base Stats:")
    stats = kb.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")

