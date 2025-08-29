import json
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
import pickle
import os

class ZanaBotTrainer:
    def __init__(self):
        self.food_data = []
        self.sheng_data = []
        self.training_data = []
        
    def load_food_dataset(self, file_path='fooddataset.json'):
        """Load and process the Kenyan food dataset"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            
            print(f"Loaded {len(data)} food recipes")
            
            # Process each recipe into training examples
            for recipe in data:
                dish_name = recipe.get('dish', '')
                ingredients = recipe.get('ingredients', [])
                instructions = recipe.get('instructions', [])
                tips = recipe.get('tips', '')
                
                # Create training examples for food-related queries
                training_examples = [
                    {
                        'input': f"how to cook {dish_name.lower()}",
                        'output': f"To cook {dish_name}, you'll need: {', '.join(ingredients)}. Steps: {' '.join(instructions)}. {tips}",
                        'category': 'food_recipe'
                    },
                    {
                        'input': f"recipe for {dish_name.lower()}",
                        'output': f"Here's the recipe for {dish_name}: Ingredients: {', '.join(ingredients)}. Instructions: {' '.join(instructions)}. {tips}",
                        'category': 'food_recipe'
                    },
                    {
                        'input': f"what is {dish_name.lower()}",
                        'output': f"{dish_name} is a traditional Kenyan dish. To make it, you need: {', '.join(ingredients)}. {tips}",
                        'category': 'food_info'
                    }
                ]
                
                self.training_data.extend(training_examples)
                
        except Exception as e:
            print(f"Error loading food dataset: {e}")
    
    def load_sheng_dataset(self, file_path='shengdataset.json'):
        """Load and process the Sheng language dataset"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            
            print(f"Loaded {len(data)} Sheng terms")
            
            # Process each Sheng term into training examples
            for term_data in data:
                term = term_data.get('term', '')
                meaning = term_data.get('meaning', '')
                context = term_data.get('context', '')
                example = term_data.get('example', '')
                
                # Create training examples for Sheng-related queries
                training_examples = [
                    {
                        'input': f"what does {term.lower()} mean",
                        'output': f"'{term}' means '{meaning}'. It's used in {context}. Example: {example}",
                        'category': 'sheng_translation'
                    },
                    {
                        'input': f"translate {term.lower()}",
                        'output': f"The Sheng term '{term}' translates to '{meaning}' in English. Context: {context}. Example: {example}",
                        'category': 'sheng_translation'
                    },
                    {
                        'input': f"how to use {term.lower()}",
                        'output': f"'{term}' is used to mean '{meaning}'. You can use it like this: {example}",
                        'category': 'sheng_usage'
                    }
                ]
                
                self.training_data.extend(training_examples)
                
        except Exception as e:
            print(f"Error loading Sheng dataset: {e}")
    
    def create_additional_training_data(self):
        """Create additional training data for general conversation and mental health support"""
        additional_data = [
            # Mental health support examples
            {
                'input': 'i feel sad',
                'output': 'I\'m sorry you\'re feeling sad. It\'s okay to feel this way. Would you like to talk about what\'s making you feel this way? Remember, you\'re not alone in this.',
                'category': 'mental_health'
            },
            {
                'input': 'i need help',
                'output': 'I\'m here to help you. What\'s going on? You can talk to me about anything that\'s on your mind. Remember, it\'s brave to ask for help.',
                'category': 'mental_health'
            },
            {
                'input': 'i feel anxious',
                'output': 'Anxiety can be really challenging. Let\'s take a moment to breathe together. Can you tell me more about what\'s making you feel anxious?',
                'category': 'mental_health'
            },
            
            # General conversation examples
            {
                'input': 'hello',
                'output': 'Hello! How are you feeling today? I\'m here to chat and support you.',
                'category': 'greeting'
            },
            {
                'input': 'hi',
                'output': 'Hi there! How\'s your day going? I\'m here if you need someone to talk to.',
                'category': 'greeting'
            },
            {
                'input': 'how are you',
                'output': 'I\'m doing well, thank you for asking! How are you feeling today?',
                'category': 'greeting'
            },
            
            # Self-improvement examples
            {
                'input': 'i want to learn something new',
                'output': 'That\'s great! There are so many things you can learn. Would you like to try cooking Kenyan food, learn some Sheng, or explore other hobbies?',
                'category': 'self_improvement'
            },
            {
                'input': 'what can i do to improve myself',
                'output': 'There are many ways to improve yourself! You could learn a new skill, try cooking Kenyan recipes, practice a language, or pick up a new hobby. What interests you?',
                'category': 'self_improvement'
            },
            {
                'input': 'i want to cook kenyan food',
                'output': 'Great choice! Kenyan food is delicious and diverse. I can help you with recipes for dishes like ugali, chapati, sukuma wiki, and many more. What would you like to try?',
                'category': 'food_interest'
            }
        ]
        
        self.training_data.extend(additional_data)
    
    def save_training_data(self, output_file='training_data.json'):
        """Save the processed training data to a JSON file"""
        try:
            with open(output_file, 'w', encoding='utf-8') as file:
                json.dump(self.training_data, file, indent=2, ensure_ascii=False)
            
            print(f"Training data saved to {output_file}")
            print(f"Total training examples: {len(self.training_data)}")
            
            # Print category distribution
            categories = {}
            for example in self.training_data:
                cat = example['category']
                categories[cat] = categories.get(cat, 0) + 1
            
            print("\nCategory distribution:")
            for cat, count in categories.items():
                print(f"  {cat}: {count} examples")
                
        except Exception as e:
            print(f"Error saving training data: {e}")
    
    def create_response_patterns(self):
        """Create response patterns for the chatbot"""
        patterns = {
            'food_recipe': [
                "Here's how to make {dish}: {instructions}",
                "To cook {dish}, you'll need: {ingredients}. Steps: {instructions}",
                "The recipe for {dish} is: {instructions}"
            ],
            'sheng_translation': [
                "'{term}' means '{meaning}' in English. Example: {example}",
                "The Sheng word '{term}' translates to '{meaning}'. You can use it like: {example}",
                "In Sheng, '{term}' means '{meaning}'. Context: {context}"
            ],
            'mental_health': [
                "I understand you're feeling {emotion}. It's okay to feel this way. Would you like to talk more about it?",
                "I'm here to listen and support you. What's on your mind?",
                "Remember, you're not alone in this. I'm here to help you through this."
            ]
        }
        
        # Save patterns
        with open('response_patterns.json', 'w', encoding='utf-8') as file:
            json.dump(patterns, file, indent=2, ensure_ascii=False)
        
        print("Response patterns saved to response_patterns.json")
    
    def train(self):
        """Main training function"""
        print("Starting ZanaBot training process...")
        
        # Load datasets
        self.load_food_dataset()
        self.load_sheng_dataset()
        
        # Create additional training data
        self.create_additional_training_data()
        
        # Save training data
        self.save_training_data()
        
        # Create response patterns
        self.create_response_patterns()
        
        print("\nTraining data preparation completed!")
        print("You can now use this data to fine-tune your AI model or integrate it with your chatbot.")

def main():
    trainer = ZanaBotTrainer()
    trainer.train()

if __name__ == "__main__":
    main() 