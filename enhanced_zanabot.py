import json
import re
import random
from typing import Dict, List, Optional

class EnhancedZanaBot:
    def __init__(self):
        self.training_data = {}
        self.response_patterns = {}
        self.food_recipes = {}
        self.sheng_terms = {}
        self.load_training_data()
        
    def load_training_data(self):
        """Load training data and response patterns"""
        try:
            # Load training data
            with open('training_data.json', 'r', encoding='utf-8') as file:
                self.training_data = json.load(file)
            
            # Load response patterns
            with open('response_patterns.json', 'r', encoding='utf-8') as file:
                self.response_patterns = json.load(file)
            
            # Load original datasets for direct access
            with open('fooddataset.json', 'r', encoding='utf-8') as file:
                food_data = json.load(file)
                for recipe in food_data:
                    self.food_recipes[recipe['dish'].lower()] = recipe
            
            with open('shengdataset.json', 'r', encoding='utf-8') as file:
                sheng_data = json.load(file)
                for term in sheng_data:
                    self.sheng_terms[term['term'].lower()] = term
                    
            print("Enhanced ZanaBot initialized successfully!")
            
        except FileNotFoundError:
            print("Training data not found. Please run train_zanabot.py first.")
        except Exception as e:
            print(f"Error loading training data: {e}")
    
    def get_best_match(self, user_input: str, category: str = None) -> Optional[Dict]:
        """Find the best matching training example"""
        user_input_lower = user_input.lower()
        
        # Filter by category if specified
        candidates = self.training_data
        if category:
            candidates = [ex for ex in self.training_data if ex['category'] == category]
        
        best_match = None
        best_score = 0
        
        for example in candidates:
            input_text = example['input'].lower()
            
            # Simple keyword matching
            score = 0
            user_words = set(user_input_lower.split())
            example_words = set(input_text.split())
            
            # Count matching words
            common_words = user_words.intersection(example_words)
            score = len(common_words) / max(len(user_words), len(example_words))
            
            # Bonus for exact matches
            if user_input_lower in input_text or input_text in user_input_lower:
                score += 0.5
            
            if score > best_score:
                best_score = score
                best_match = example
        
        return best_match if best_score > 0.3 else None
    
    def get_food_recipe(self, dish_name: str) -> str:
        """Get detailed recipe for a specific dish"""
        dish_lower = dish_name.lower()
        
        if dish_lower in self.food_recipes:
            recipe = self.food_recipes[dish_lower]
            ingredients = ', '.join(recipe['ingredients'])
            instructions = ' '.join(recipe['instructions'])
            tips = recipe.get('tips', '')
            
            response = f"Here's how to make {recipe['dish']}:\n\n"
            response += f"**Ingredients:** {ingredients}\n\n"
            response += f"**Instructions:** {instructions}\n\n"
            if tips:
                response += f"**Tips:** {tips}"
            
            return response
        else:
            # Suggest similar dishes
            suggestions = []
            for dish in self.food_recipes.keys():
                if any(word in dish for word in dish_lower.split()):
                    suggestions.append(dish)
            
            if suggestions:
                return f"I don't have a recipe for '{dish_name}', but I can help you with: {', '.join(suggestions[:3])}. Which one would you like to try?"
            else:
                return f"I don't have a recipe for '{dish_name}' yet. Would you like to try ugali, chapati, sukuma wiki, or nyama choma?"
    
    def get_sheng_translation(self, term: str) -> str:
        """Get Sheng translation and usage"""
        term_lower = term.lower()
        
        if term_lower in self.sheng_terms:
            sheng_data = self.sheng_terms[term_lower]
            return f"'{sheng_data['term']}' means '{sheng_data['meaning']}' in English. It's used in {sheng_data['context']}. Example: {sheng_data['example']}"
        else:
            # Suggest similar terms
            suggestions = []
            for sheng_term in self.sheng_terms.keys():
                if any(word in sheng_term for word in term_lower.split()):
                    suggestions.append(sheng_term)
            
            if suggestions:
                return f"I don't know the Sheng term '{term}', but here are some similar ones: {', '.join(suggestions[:3])}. Which one would you like to learn about?"
            else:
                return f"I don't know the Sheng term '{term}' yet. Would you like to learn some common Sheng words like 'mzito', 'kukam', or 'mabeste'?"
    
    def get_mental_health_response(self, user_input: str) -> str:
        """Generate mental health support responses"""
        user_input_lower = user_input.lower()
        
        # Identify emotions and provide appropriate support
        if any(word in user_input_lower for word in ['sad', 'depressed', 'down', 'unhappy']):
            return "I'm sorry you're feeling sad. It's okay to feel this way, and you're not alone. Would you like to talk about what's making you feel this way? Remember, it's brave to acknowledge your feelings."
        
        elif any(word in user_input_lower for word in ['anxious', 'worried', 'nervous', 'stressed']):
            return "Anxiety can be really challenging. Let's take a moment to breathe together. Can you tell me more about what's making you feel anxious? Sometimes talking about it can help."
        
        elif any(word in user_input_lower for word in ['angry', 'frustrated', 'mad']):
            return "It's natural to feel angry sometimes. What's making you feel this way? It's okay to feel angry, but it's also important to find healthy ways to express it."
        
        elif any(word in user_input_lower for word in ['lonely', 'alone', 'isolated']):
            return "Feeling lonely can be really hard. You're not alone in feeling this way. Would you like to talk about what's making you feel lonely? Sometimes connecting with others, even just talking, can help."
        
        else:
            return "I'm here to listen and support you. What's on your mind? You can talk to me about anything that's bothering you."
    
    def get_self_improvement_suggestions(self) -> str:
        """Provide self-improvement suggestions"""
        suggestions = [
            "Try cooking a new Kenyan recipe - it's a great way to learn about your culture and develop a useful skill!",
            "Learn some Sheng words - it can help you connect better with Kenyan youth culture.",
            "Practice a new hobby like gardening, drawing, or playing a musical instrument.",
            "Read a book in English or Swahili to improve your language skills.",
            "Try some physical activities like walking, dancing, or playing sports.",
            "Learn to meditate or practice mindfulness to improve your mental well-being."
        ]
        
        return f"Here are some great ways to improve yourself:\n\n" + "\n".join([f"• {suggestion}" for suggestion in random.sample(suggestions, 3)])
    
    def generate_response(self, user_input: str) -> str:
        """Generate a response based on user input"""
        user_input_lower = user_input.lower()
        
        # Check for food-related queries
        if any(word in user_input_lower for word in ['cook', 'recipe', 'food', 'dish', 'meal']):
            # Extract dish name
            for dish in self.food_recipes.keys():
                if dish in user_input_lower:
                    return self.get_food_recipe(dish)
            
            # If no specific dish mentioned, suggest some
            return "I can help you with many Kenyan recipes! Would you like to learn how to make ugali, chapati, sukuma wiki, nyama choma, or mandazi? Just ask me for the recipe!"
        
        # Check for Sheng-related queries
        elif any(word in user_input_lower for word in ['sheng', 'translate', 'meaning', 'what does']):
            # Extract Sheng term
            for term in self.sheng_terms.keys():
                if term in user_input_lower:
                    return self.get_sheng_translation(term)
            
            return "I can help you learn Sheng! Some popular terms are 'mzito' (cool/awesome), 'kukam' (to be caught), and 'mabeste' (friends). Ask me what any of these mean!"
        
        # Check for mental health support
        elif any(word in user_input_lower for word in ['sad', 'anxious', 'worried', 'depressed', 'lonely', 'angry', 'help', 'feel']):
            return self.get_mental_health_response(user_input)
        
        # Check for self-improvement
        elif any(word in user_input_lower for word in ['improve', 'learn', 'new skill', 'hobby', 'better']):
            return self.get_self_improvement_suggestions()
        
        # Check for greetings
        elif any(word in user_input_lower for word in ['hello', 'hi', 'hey']):
            return "Hello! How are you feeling today? I'm here to chat, help you with Kenyan recipes, teach you Sheng, or just listen if you need someone to talk to."
        
        # Try to find a matching training example
        best_match = self.get_best_match(user_input)
        if best_match:
            return best_match['output']
        
        # Default response
        return "I'm here to help you! I can assist with Kenyan recipes, teach you Sheng, provide mental health support, or suggest self-improvement activities. What would you like to explore?"

# Example usage
if __name__ == "__main__":
    bot = EnhancedZanaBot()
    
    # Test the bot
    test_inputs = [
        "How do I cook ugali?",
        "What does mzito mean?",
        "I feel sad today",
        "I want to learn something new",
        "Hello!",
        "Tell me about Kenyan food"
    ]
    
    print("Testing Enhanced ZanaBot:\n")
    for user_input in test_inputs:
        print(f"User: {user_input}")
        response = bot.generate_response(user_input)
        print(f"Bot: {response}\n")
        print("-" * 50) 