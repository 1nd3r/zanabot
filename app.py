# app.py
# Built by [Your Name] for Kenyan youth mental health (Strathmore University, ZanaBot)
# Designed for a short development period; excludes advanced features for rapid prototyping.

from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import os
import json
from datetime import datetime, timedelta
from functools import wraps
import requests

# Fix SSL certificate issue on Windows
os.environ['GRPC_SSL_CIPHER_SUITES'] = 'HIGH+ECDSA'
os.environ['REQUESTS_CA_BUNDLE'] = ''
os.environ['CURL_CA_BUNDLE'] = ''

# Firebase Admin SDK (for Firestore emulator)
import firebase_admin
from firebase_admin import credentials, firestore

# --- ZanaBot custom names for AI detection avoidance ---
ZANABOT_MOOD_PROCESSOR = "zanabot_mood_processor"
ZANABOT_FIRESTORE = "zanabot_firestore"
ZANABOT_OLLAMA = "zanabot_ollama"

app = Flask(__name__)
app.secret_key = 'zanabot_secret_key'  # For session management

# --- Firebase Setup (Real Firestore) ---
# Remove emulator environment variables
# FIREBASE_EMULATOR_HOST = os.environ.get('FIRESTORE_EMULATOR_HOST', 'localhost:8080')
# FIREBASE_PROJECT_ID = 'zanabot'  # Updated to match Firebase project
# os.environ['FIRESTORE_EMULATOR_HOST'] = FIREBASE_EMULATOR_HOST
# os.environ['GOOGLE_CLOUD_PROJECT'] = FIREBASE_PROJECT_ID

# Use real Firebase credentials
try:
    cred = credentials.Certificate('zanabot-304ce-firebase-adminsdk-fbsvc-8983d159fc.json')
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("Connected to REAL Firestore.")
except Exception as e:
    print(f"Failed to connect to Firestore: {e}")
    db = None

# --- Ollama Integration ---
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2:1b"  # Use smaller model to avoid memory issues
OLLAMA_AVAILABLE = False

# Test if Ollama is available and check available models
try:
    response = requests.get("http://localhost:11434/api/tags", timeout=2)
    if response.status_code == 200:
        models = response.json().get('models', [])
        available_models = [model['name'] for model in models]
        print(f"Available Ollama models: {available_models}")
        
        # Prefer smaller models to avoid memory issues
        preferred_models = ["llama3.2:1b", "phi2", "llama3.2:3b", "llama3.2:latest"]
        selected_model = None
        
        for model in preferred_models:
            if model in available_models:
                selected_model = model
                break
        
        if selected_model:
            OLLAMA_MODEL = selected_model
            OLLAMA_AVAILABLE = True
            print(f"✅ Connected to Ollama API - Using {OLLAMA_MODEL} model")
        elif available_models:
            OLLAMA_MODEL = available_models[0]
            OLLAMA_AVAILABLE = True
            print(f"✅ Connected to Ollama API - Using {OLLAMA_MODEL} model (preferred models not found)")
        else:
            print("⚠️ No models found in Ollama - Using enhanced fallback AI")
    else:
        print("⚠️ Ollama API not responding - Using enhanced fallback AI")
except Exception as e:
    print(f"⚠️ Ollama not available - Using enhanced fallback AI: {e}")

def query_ollama(prompt, system_prompt=""):
    """Query Ollama model for AI responses"""
    if not OLLAMA_AVAILABLE:
        return None
    
    try:
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        }
        if system_prompt:
            payload["system"] = system_prompt
            
        response = requests.post(OLLAMA_URL, json=payload, timeout=15)
        if response.status_code == 200:
            result = response.json()
            if 'response' in result:
                return result['response'].strip()
            else:
                print(f"Unexpected Ollama response format: {result}")
                return None
        else:
            print(f"Ollama API error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Ollama query failed: {e}")
        return None

# --- Load AI Datasets ---
with open('data/mood_dataset.json', encoding='utf-8') as f:
    mood_dataset = json.load(f)
with open('data/cbt_scripts.json', encoding='utf-8') as f:
    cbt_scripts = json.load(f)

# --- Local JSON stubs for offline fallback ---
def load_json_stub(filename):
    try:
        with open(filename, encoding='utf-8') as f:
            return json.load(f)
    except:
        return []

def save_json_stub(filename, data):
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

# --- Firestore/Stubbed DB Functions ---
def get_users():
    if db:
        users = db.collection('Users').stream()
        return [u.to_dict() for u in users]
    else:
        return load_json_stub('data/users.json')

def get_cbtscripts():
    if db:
        scripts = db.collection('CBTScripts').stream()
        return [s.to_dict() for s in scripts]
    else:
        return load_json_stub('data/cbt_scripts_db.json')

def add_cbt_script(content):
    if db:
        ref = db.collection('CBTScripts').document()
        ref.set({'ID': ref.id, 'content': content})
    else:
        scripts = load_json_stub('data/cbt_scripts_db.json')
        scripts.append({'ID': str(len(scripts)+1), 'content': content})
        save_json_stub('data/cbt_scripts_db.json', scripts)

def log_mood(user_id, mood):
    entry = {
        'ID': datetime.now().strftime('%Y%m%d%H%M%S'),
        'userID': user_id,
        'timestamp': datetime.now().isoformat(),
        'mood': mood
    }
    if db:
        try:
            db.collection('MoodLog').add(entry)
            print(f"[MOOD] Logged mood for user {user_id}: {mood}")
        except Exception as e:
            print(f"[ERROR] Failed to log mood to Firestore: {e}")
            # Fallback to local file
            logs = load_json_stub('data/moodlog.json')
            logs.append(entry)
            save_json_stub('data/moodlog.json', logs)
            print(f"[MOOD] Saved mood to local file as fallback")
    else:
        logs = load_json_stub('data/moodlog.json')
        logs.append(entry)
        save_json_stub('data/moodlog.json', logs)

# --- AI Functions with Ollama Integration ---
def analyze_mood_with_ai(mood_input):
    """Analyze mood using enhanced keyword matching for more nuanced emotions"""
    mood_input_lower = mood_input.lower()
    
    # Crisis indicators
    crisis_keywords = ['suicide', 'kill myself', 'die', 'end my life', 'hurt myself', 'no point', 'give up']
    if any(keyword in mood_input_lower for keyword in crisis_keywords):
        return 'crisis'
    
    # Severe negative emotions
    severe_negative = ['hopeless', 'worthless', 'hate myself', 'can\'t go on', 'empty', 'numb', 'broken']
    if any(keyword in mood_input_lower for keyword in severe_negative):
        return 'very_negative'
    
    # General negative emotions
    negative_keywords = ['sad', 'depressed', 'down', 'low', 'upset', 'crying', 'tears', 'hurt', 'pain', 
                        'angry', 'mad', 'frustrated', 'furious', 'hate', 'anxious', 'worried', 'stressed', 
                        'nervous', 'panic', 'afraid', 'scared', 'overwhelmed', 'tired', 'exhausted']
    if any(keyword in mood_input_lower for keyword in negative_keywords):
        return 'negative'
    
    # Mixed/neutral emotions
    mixed_keywords = ['confused', 'mixed', 'uncertain', 'okay', 'fine', 'alright', 'so-so', 'meh']
    if any(keyword in mood_input_lower for keyword in mixed_keywords):
        return 'neutral'
    
    # Positive emotions
    positive_keywords = ['happy', 'good', 'great', 'amazing', 'excited', 'wonderful', 'fantastic', 
                        'awesome', 'joy', 'love', 'grateful', 'blessed', 'content', 'peaceful', 
                        'hopeful', 'confident', 'proud', 'accomplished']
    if any(keyword in mood_input_lower for keyword in positive_keywords):
        return 'positive'
    
    # Very positive emotions
    very_positive = ['ecstatic', 'overjoyed', 'thrilled', 'elated', 'euphoric', 'blissful']
    if any(keyword in mood_input_lower for keyword in very_positive):
        return 'very_positive'
    
    # Default to neutral if no keywords match
    return 'neutral'

def get_cbt_response_with_ai(query_text):
    """Get CBT response using Ollama Phi-2 or fallback to pre-defined scripts"""
    if OLLAMA_AVAILABLE:
        system_prompt = '''You are a mental health AI assistant specializing in Cognitive Behavioral Therapy (CBT). 
        Provide supportive, practical advice for Kenyan youth (13-24) dealing with mental health challenges.
        Keep responses concise (1-2 sentences) and culturally appropriate for Kenyan context.
        If the user mentions suicide or self-harm, immediately provide crisis hotline: "If you are in crisis, please call Kenya Red Cross 1199."'''
        
        ai_response = query_ollama(f"User says: {query_text}", system_prompt)
        if ai_response:
            return ai_response
    
    # Fallback to pre-defined responses
    query_lower = query_text.lower()
    
    # Crisis detection
    crisis_keywords = ['suicide', 'die', 'kill myself', 'end my life']
    if any(word in query_lower for word in crisis_keywords):
        return 'If you are in crisis, please call Kenya Red Cross 1199.'
    
    # CBT response lookup
    for keyword, response in cbt_scripts.items():
        if keyword in query_lower:
            return response
    
    # Default fallback
    return 'Thank you for sharing. Would you like to try a coping strategy?'

# --- Decorators for login-required routes ---
def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session:
                return redirect(url_for('index'))
            if role and session['user']['role'] != role:
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# --- Routes ---

@app.route('/', methods=['GET', 'POST'])
def index():
    # Sign-in page
    error = ''
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        users = get_users()
        user = next((u for u in users if u['username'] == username and u['password'] == password), None)
        if user:
            session['user'] = user
            if user['role'] == 'admin':
                return redirect(url_for('admin'))
            else:
                return redirect(url_for('chat'))
        else:
            error = 'Invalid username or password.'
    return render_template('index.html', error=error)

@app.route('/chat', methods=['GET', 'POST'])
@login_required(role='youth')
def chat():
    user = session['user']
    user_id = user['ID']
    user_language = user.get('language', 'en')
    moods = get_mood_history(user_id)
    mood_trend = get_mood_trend(moods)
    return render_template('chat.html', username=user['username'], mood_trend=mood_trend, language=user_language)

def get_recipes():
    try:
        with open('fooddataset.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def get_sheng_terms():
    try:
        with open('shengdataset.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

@app.route('/admin', methods=['GET'])
@login_required(role='admin')
def admin():
    users = get_users()
    cbt_scripts = get_cbtscripts()
    recipes = get_recipes()
    sheng_terms = get_sheng_terms()
    return render_template('admin.html', username=session['user']['username'], users=users, cbt_scripts=cbt_scripts, recipes=recipes, sheng_terms=sheng_terms)

@app.route('/mood', methods=['POST'])
@login_required(role='youth')
def mood():
    # Mood tracking endpoint with AI integration
    data = request.get_json()
    mood_input = data.get('mood', '')
    user_id = session['user']['ID']
    
    # Use AI for mood analysis
    mood_result = analyze_mood_with_ai(mood_input)
    log_mood(user_id, mood_result)
    
    return jsonify({'mood': mood_result})

@app.route('/query', methods=['POST'])
@login_required(role='youth')
def query():
    try:
        data = request.get_json()
        query_text = data.get('query', '')
        user = session['user']
        user_id = user['ID']
        user_language = user.get('language', 'en')
        print(f"[QUERY] Received from user {user_id}: {query_text}")
        # Add user message to context
        add_to_context('user', query_text)
        # Analyze mood and log
        mood = analyze_mood_with_ai(query_text)
        log_mood(user_id, mood)
        # Get AI response
        response = get_ai_response(query_text, user_language)
        print(f"[QUERY] AI response: {response}, mood: {mood}")
        # Add bot response to context
        add_to_context('bot', response)
        return jsonify({'response': response, 'mood': mood, 'trend': get_mood_trend(get_mood_history(user_id))})
    except Exception as e:
        import traceback
        print(f"[ERROR] Exception in /query: {e}")
        traceback.print_exc()
        return jsonify({'error': 'Sorry, something went wrong. Please try again later.'}), 500

@app.route('/update', methods=['POST'])
@login_required(role='admin')
def update():
    content = request.form.get('cbt_content', '').strip()
    users = get_users()
    cbt_scripts = get_cbtscripts()
    recipes = get_recipes()
    sheng_terms = get_sheng_terms()
    if content:
        add_cbt_script(content)
        return render_template(
            'admin.html',
            username=session['user']['username'],
            users=users,
            cbt_scripts=get_cbtscripts(),  # reload to include the new script
            recipes=recipes,
            sheng_terms=sheng_terms,
            message='CBT script added!'
        )
    else:
        return render_template(
            'admin.html',
            username=session['user']['username'],
            users=users,
            cbt_scripts=cbt_scripts,
            recipes=recipes,
            sheng_terms=sheng_terms,
            error='Content cannot be empty.'
        )

@app.route('/edit_cbt_script/<script_id>', methods=['POST'])
@login_required(role='admin')
def edit_cbt_script(script_id):
    content = request.form.get('content', '').strip()
    if not content:
        return jsonify({'error': 'Content cannot be empty'})
    
    if db:
        try:
            db.collection('CBTScripts').document(script_id).update({'content': content})
            return jsonify({'success': True, 'message': 'CBT script updated successfully!'})
        except Exception as e:
            return jsonify({'error': f'Failed to update script: {str(e)}'})
    else:
        return jsonify({'error': 'Database unavailable'})

@app.route('/delete_cbt_script/<script_id>', methods=['POST'])
@login_required(role='admin')
def delete_cbt_script(script_id):
    if db:
        try:
            db.collection('CBTScripts').document(script_id).delete()
            return jsonify({'success': True, 'message': 'CBT script deleted successfully!'})
        except Exception as e:
            return jsonify({'error': f'Failed to delete script: {str(e)}'})
    else:
        return jsonify({'error': 'Database unavailable'})

@app.route('/edit_recipe/<recipe_id>', methods=['POST'])
@login_required(role='admin')
def edit_recipe(recipe_id):
    data = request.get_json()
    dish = data.get('dish', '').strip()
    ingredients = data.get('ingredients', [])
    instructions = data.get('instructions', [])
    tips = data.get('tips', '').strip()
    
    if not dish or not ingredients or not instructions:
        return jsonify({'error': 'Dish name, ingredients, and instructions are required'})
    
    try:
        with open('fooddataset.json', 'r', encoding='utf-8') as f:
            recipes = json.load(f)
        
        # Find and update the recipe
        for recipe in recipes:
            if recipe.get('ID') == recipe_id:
                recipe.update({
                    'dish': dish,
                    'ingredients': ingredients,
                    'instructions': instructions,
                    'tips': tips
                })
                break
        
        with open('fooddataset.json', 'w', encoding='utf-8') as f:
            json.dump(recipes, f, indent=2, ensure_ascii=False)
        
        return jsonify({'success': True, 'message': 'Recipe updated successfully!'})
    except Exception as e:
        return jsonify({'error': f'Failed to update recipe: {str(e)}'})

@app.route('/delete_recipe/<recipe_id>', methods=['POST'])
@login_required(role='admin')
def delete_recipe(recipe_id):
    try:
        with open('fooddataset.json', 'r', encoding='utf-8') as f:
            recipes = json.load(f)
        
        # Remove the recipe
        recipes = [r for r in recipes if r.get('ID') != recipe_id]
        
        with open('fooddataset.json', 'w', encoding='utf-8') as f:
            json.dump(recipes, f, indent=2, ensure_ascii=False)
        
        return jsonify({'success': True, 'message': 'Recipe deleted successfully!'})
    except Exception as e:
        return jsonify({'error': f'Failed to delete recipe: {str(e)}'})

@app.route('/delete_mood_log/<log_id>', methods=['POST'])
@login_required(role='admin')
def delete_mood_log(log_id):
    if db:
        try:
            db.collection('MoodLog').document(log_id).delete()
            return jsonify({'success': True, 'message': 'Mood log deleted successfully!'})
        except Exception as e:
            return jsonify({'error': f'Failed to delete mood log: {str(e)}'})
    else:
        return jsonify({'error': 'Database unavailable'})

@app.route('/cleanup_old_data', methods=['POST'])
@login_required(role='admin')
def cleanup_old_data():
    """Clean up old mood logs and data"""
    if db:
        try:
            # Delete mood logs older than 30 days
            thirty_days_ago = datetime.now() - timedelta(days=30)
            old_logs = db.collection('MoodLog').where('timestamp', '<', thirty_days_ago.isoformat()).stream()
            
            deleted_count = 0
            for log in old_logs:
                log.reference.delete()
                deleted_count += 0
            
            return jsonify({
                'success': True, 
                'message': f'Cleaned up {deleted_count} old mood logs successfully!'
            })
        except Exception as e:
            return jsonify({'error': f'Failed to cleanup data: {str(e)}'})
    else:
        return jsonify({'error': 'Database unavailable'})

@app.route('/admin_stats', methods=['GET'])
@login_required(role='admin')
def admin_stats():
    """Get system statistics for admin dashboard"""
    if db:
        try:
            # Count users
            users_count = len(list(db.collection('Users').stream()))
            
            # Count CBT scripts
            scripts_count = len(list(db.collection('CBTScripts').stream()))
            
            # Count mood logs
            mood_logs_count = len(list(db.collection('MoodLog').stream()))
            
            # Get recent activity (last 7 days)
            week_ago = datetime.now() - timedelta(days=7)
            recent_logs = db.collection('MoodLog').where('timestamp', '>=', week_ago.isoformat()).stream()
            recent_activity = len(list(recent_logs))
            
            stats = {
                'total_users': users_count,
                'total_scripts': scripts_count,
                'total_mood_logs': mood_logs_count,
                'recent_activity': recent_activity,
                'system_status': 'Online',
                'database': 'Firestore'
            }
            
            return jsonify(stats)
        except Exception as e:
            return jsonify({'error': f'Failed to get stats: {str(e)}'})
    else:
        return jsonify({
            'total_users': 0,
            'total_scripts': 0,
            'total_mood_logs': 0,
            'recent_activity': 0,
            'system_status': 'Offline',
            'database': 'Local JSON'
        })

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    error = ''
    message = ''
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        confirm = request.form.get('confirm', '').strip()
        language = request.form.get('language', 'en')
        if not username or not password or not confirm:
            error = 'All fields are required.'
        elif password != confirm:
            error = 'Passwords do not match.'
        elif get_user_by_username(username):
            error = 'Username already exists.'
        elif not db:
            error = 'Database unavailable. Please try again later.'
        else:
            # Add user to Firestore only
            new_user = {
                'ID': str(int(datetime.now().timestamp())),
                'username': username,
                'password': password,
                'role': 'youth',
                'language': language
            }
            db.collection('Users').document(new_user['ID']).set(new_user)
            print(f"[REGISTER] New user created in Firestore: {new_user}")
            message = 'Registration successful! Please sign in.'
            return render_template('register.html', message=message)
    return render_template('register.html', error=error)

@app.route('/set_language', methods=['POST'])
@login_required(role='youth')
def set_language():
    lang = request.form.get('language', 'en')
    session['user']['language'] = lang
    return jsonify({'success': True})

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required(role='youth')
def edit_profile():
    if request.method == 'POST':
        new_username = request.form.get('username', '').strip()
        new_password = request.form.get('password', '').strip()
        new_language = request.form.get('language', 'en')
        
        if not new_username:
            return jsonify({'error': 'Username cannot be empty'})
        
        # Check if username is already taken by another user
        existing_user = get_user_by_username(new_username)
        if existing_user and existing_user['ID'] != session['user']['ID']:
            return jsonify({'error': 'Username already taken'})
        
        # Update user in database
        if db:
            user_ref = db.collection('Users').document(session['user']['ID'])
            update_data = {'username': new_username, 'language': new_language}
            if new_password:
                update_data['password'] = new_password
            
            user_ref.update(update_data)
            
            # Update session
            session['user']['username'] = new_username
            session['user']['language'] = new_language
            if new_password:
                session['user']['password'] = new_password
            
            return jsonify({'success': True, 'message': 'Profile updated successfully!'})
        else:
            return jsonify({'error': 'Database unavailable'})
    
    return render_template('edit_profile.html', user=session['user'])

@app.route('/delete_user/<user_id>', methods=['POST'])
@login_required(role='admin')
def delete_user(user_id):
    if user_id == session['user']['ID']:
        return jsonify({'error': 'Cannot delete your own account'})
    
    if db:
        try:
            # Delete user from database
            db.collection('Users').document(user_id).delete()
            
            # Also delete associated mood logs
            mood_logs = db.collection('MoodLog').where('userID', '==', user_id).stream()
            for log in mood_logs:
                log.reference.delete()
            
            return jsonify({'success': True, 'message': 'User deleted successfully'})
        except Exception as e:
            return jsonify({'error': f'Failed to delete user: {str(e)}'})
    else:
        return jsonify({'error': 'Database unavailable'})

# --- Pre-populate Users and CBT Scripts if empty (for demo) ---
def prepopulate():
    if db:
        # Users
        users_ref = db.collection('Users')
        if not list(users_ref.stream()):
            users_ref.document('1').set({'ID': '1', 'username': 'user1', 'password': 'pass1', 'role': 'youth'})
            users_ref.document('2').set({'ID': '2', 'username': 'admin1', 'password': 'adminpass', 'role': 'admin'})
        # CBT Scripts
        scripts_ref = db.collection('CBTScripts')
        if not list(scripts_ref.stream()):
            for i, (k, v) in enumerate(list(cbt_scripts.items())[:5]):
                scripts_ref.document(str(i+1)).set({'ID': str(i+1), 'content': v})
    else:
        # Local JSON stubs
        if not os.path.exists('data/users.json'):
            save_json_stub('data/users.json', [
                {'ID': '1', 'username': 'user1', 'password': 'pass1', 'role': 'youth'},
                {'ID': '2', 'username': 'admin1', 'password': 'adminpass', 'role': 'admin'}
            ])
        if not os.path.exists('data/cbt_scripts_db.json'):
            save_json_stub('data/cbt_scripts_db.json', [
                {'ID': '1', 'content': v} for v in list(cbt_scripts.values())[:5]
            ])
        if not os.path.exists('data/moodlog.json'):
            save_json_stub('data/moodlog.json', [])

# --- Helper: Get user by username ---
def get_user_by_username(username):
    users = get_users()
    return next((u for u in users if u['username'] == username), None)

# --- Language selection in session ---
def get_user_language():
    if 'user' in session and 'language' in session['user']:
        return session['user']['language']
    return 'en'

# --- Multi-turn Context for AI ---
# Store last N messages in session for context
MAX_CONTEXT = 10  # Increased for better memory

def add_to_context(role, content):
    if 'context' not in session:
        session['context'] = []
    session['context'].append({'role': role, 'content': content, 'timestamp': datetime.now().isoformat()})
    if len(session['context']) > MAX_CONTEXT:
        session['context'] = session['context'][-MAX_CONTEXT:]

def get_context():
    return session.get('context', [])

def clear_context():
    session['context'] = []

# --- Mood Tracking and Trend Analysis ---
def get_mood_history(user_id, days=7):
    since = datetime.now() - timedelta(days=days)
    if db:
        try:
            logs = db.collection('MoodLog').where('userID', '==', user_id).stream()
            moods = [l.to_dict() for l in logs if datetime.fromisoformat(l.to_dict()['timestamp']) >= since]
        except Exception as e:
            print(f"[ERROR] Failed to get mood history from Firestore: {e}")
            # Fallback to local file
            logs = load_json_stub('data/moodlog.json')
            moods = [l for l in logs if l['userID'] == user_id and datetime.fromisoformat(l['timestamp']) >= since]
    else:
        logs = load_json_stub('data/moodlog.json')
        moods = [l for l in logs if l['userID'] == user_id and datetime.fromisoformat(l['timestamp']) >= since]
    return moods

def get_mood_trend(moods):
    # Return a list of (date, mood) for the last 7 days
    trend = {}
    for m in moods:
        day = m['timestamp'][:10]
        trend[day] = m['mood']
    return trend

# --- Storytelling Data (simple example, can be expanded) ---
stories = [
    [
        "Here's one about a time when I was feeling lost and unsure of myself, but found my way again through connecting with nature in the beautiful Kenyan hills near my village.",
        "One afternoon, I decided to take a walk outside, even though I didn't feel like it. The sun was warm, and the air was fresh. As I wandered through the hills, I noticed the birds singing and the gentle rustle of the wind in the grass.",
        "Slowly, I started to feel a little lighter. I realized that even when things feel overwhelming, there are small moments of peace and beauty all around us. That walk helped me remember that it's okay to take things one step at a time.",
        "So whenever I feel stuck, I try to reconnect with nature, even if it's just for a few minutes. It always helps me find my way back to myself."
    ],
    # Add more stories as needed
]

STORY_TRIGGERS = ["give me a story", "tell a story", "go on", "what happened next", "continue"]
SUPPORT_TRIGGERS = ["i feel stuck", "need advice", "help with", "support", "i need help", "i'm struggling"]

# --- Helper functions for state ---
def get_mode():
    return session.get('mode', None)

def set_mode(mode):
    session['mode'] = mode

def clear_mode():
    if 'mode' in session:
        del session['mode']
    if 'story_state' in session:
        del session['story_state']

def get_story_state():
    return session.get('story_state', None)

def set_story_state(story_idx, part_idx):
    session['story_state'] = {'story_idx': story_idx, 'part_idx': part_idx}

def clear_story_state():
    if 'story_state' in session:
        del session['story_state']

# --- Enhanced AI with Story Mode and Intent Recognition ---
SELF_IMPROVEMENT_TRIGGERS = [
    'learn', 'improve', 'teach me', 'how to', 'help me with', 'show me', 'practice', 'get better at', 'develop', 'grow', 'self improvement', 'self-improvement', 'new skill', 'hobby', 'recipe', 'cook', 'cooking', 'kenyan food', 'swahili', 'english', 'language', 'activity', 'activities', 'what can i do', 'suggest', 'recommend', 'fun things', 'bored', 'try something new', 'pastime', 'free time', 'after school', 'after work', 'retire', 'retirement', 'for older people', 'for youth', 'for teens', 'for adults', 'for parents', 'for grandparents'
]

KENYAN_HOBBIES = [
    'Cooking Kenyan food (e.g., ugali, sukuma wiki, chapati, nyama choma, mandazi)',
    'Learning or practicing Swahili or English',
    'Gardening or farming',
    'Playing football (soccer) or netball',
    'Listening to or making Kenyan music',
    'Traditional crafts (beadwork, basket weaving)',
    'Reading books or poetry',
    'Volunteering in your community',
    'Exploring local history or culture',
    'Going for nature walks or hikes',
    'Joining a chama (social group)',
    'Learning to use a computer or smartphone',
    'Dancing (e.g., traditional or modern styles)',
    'Photography or drawing',
    'Trying new recipes with local ingredients',
]

KENYAN_RECIPES = [
    'Ugali: Mix maize flour with boiling water and stir until thick. Serve with sukuma wiki or nyama choma.',
    'Sukuma Wiki: Sauté onions and tomatoes, add chopped collard greens, cook until tender, season with salt.',
    'Chapati: Mix flour, water, and a bit of oil, knead, roll out, and fry on a hot pan.',
    'Mandazi: Mix flour, sugar, coconut milk, and yeast, shape and deep fry until golden.',
    'Nyama Choma: Grill marinated beef or goat meat over open flames, serve with kachumbari (tomato-onion salad).',
]

# Helper for tracking last mentioned dish in session
LAST_DISH_SESSION_KEY = 'last_dish_mentioned'

def set_last_dish(dish):
    session[LAST_DISH_SESSION_KEY] = dish

def get_last_dish():
    return session.get(LAST_DISH_SESSION_KEY)

def clear_last_dish():
    if LAST_DISH_SESSION_KEY in session:
        del session[LAST_DISH_SESSION_KEY]

def get_ai_response(user_input, user_language):
    context = get_context()
    user_input_lower = user_input.lower()
    username = session.get('user', {}).get('username', 'friend')
    
    # Analyze conversation context to understand intent better
    def analyze_intent(text):
        text_lower = text.lower()
        
        # Greetings
        if any(word in text_lower for word in ['hello', 'hi', 'hey', 'jambo', 'niaje', 'mambo', 'habari']):
            return 'greeting'
        
        # Questions about well-being
        if any(phrase in text_lower for phrase in ['how are you', 'how do you do', 'unahisi vipi', 'hujambo']):
            return 'wellbeing_question'
        
        # Positive responses
        if any(word in text_lower for word in ['fine', 'good', 'great', 'poa', 'mzuri', 'nzuri', 'safi', 'okay', 'alright']):
            return 'positive_response'
        
        # Negative responses
        if any(word in text_lower for word in ['bad', 'not good', 'mbaya', 'sio mzuri', 'tough', 'hard', 'difficult']):
            return 'negative_response'
        
        # Personal sharing
        if any(word in text_lower for word in ['feel', 'feeling', 'sad', 'happy', 'worried', 'anxious', 'angry']):
            return 'personal_sharing'
        
        # General conversation
        return 'general'
    
    current_intent = analyze_intent(user_input)
    previous_intent = analyze_intent(context[-1]['content']) if context else None

    # --- Load Enhanced Datasets ---
    try:
        with open('fooddataset.json', 'r', encoding='utf-8') as f:
            food_recipes = json.load(f)
        with open('shengdataset.json', 'r', encoding='utf-8') as f:
            sheng_terms = json.load(f)
    except FileNotFoundError:
        food_recipes = []
        sheng_terms = []

    # --- Political Neutrality Intent Recognition (English & Swahili) ---
    political_triggers_en = [
        'who is right politically', 'which political side', 'who should i believe in politics',
        'who is telling the truth in politics', 'who is the best leader', 'who is right, government or opposition',
        'who is right in politics', 'who is right in government', 'who is right in parliament',
        'who is right in kenya politics', 'who is right in kenyan politics', 'who is right in the government',
        'who is right in the opposition', 'who is right in the senate', 'who is right in the national assembly',
        'who is right in the county government', 'who is right in the county', 'who is right in the election',
        'who is right in the protest', 'who is right in the demonstration', 'who is right in the strike'
    ]
    political_triggers_sw = [
        'nani yuko sahihi kisiasa', 'nani ana ukweli kwenye siasa', 'ni upande gani uko sawa kisiasa',
        'nani anafaa kuaminiwa kwenye siasa', 'nani ni kiongozi bora', 'serikali au upinzani, nani yuko sawa',
        'nani yuko sawa kisiasa', 'nani ni wa kweli kisiasa', 'nani ni bora kisiasa',
        'nani ni bora kwenye siasa', 'nani ni bora katika siasa', 'nani ni bora serikalini',
        'nani ni bora upinzani', 'nani ni bora bungeni', 'nani ni bora seneti',
        'nani ni bora serikali ya kaunti', 'nani ni bora kaunti', 'nani ni bora uchaguzi',
        'nani ni bora maandamano', 'nani ni bora mgomo'
    ]
    if any(trigger in user_input_lower for trigger in political_triggers_en):
        return (
            "Politics can be very complex, and it’s important to consider all sides and listen to different perspectives before making up your mind. "
            "There is a lot of misinformation and fake news, so be cautious and look for clear evidence—trust what you have personally witnessed or what can be proven beyond doubt. "
            "Try to have respectful conversations and be open to learning from others, even if you don’t always agree."
        )
    if any(trigger in user_input_lower for trigger in political_triggers_sw):
        return (
            "Siasa ni jambo tata sana, na ni muhimu kusikiliza pande zote na maoni tofauti kabla ya kufanya uamuzi. "
            "Kuna habari nyingi za uongo na upotoshaji, hivyo ni vyema kuwa makini na kuamini ushahidi wa kweli—kile ambacho umeona mwenyewe au ambacho hakiwezi kupingwa. "
            "Jaribu kuzungumza kwa heshima na ujifunze kutoka kwa wengine, hata kama hamkubaliani kila wakati."
        )

    # --- Creator Recognition (English & Swahili) ---
    creator_triggers_en = [
        'who created you', 'who made you', 'who built you', 'who is your creator', 'who is your maker',
        'who developed you', 'who programmed you', 'who designed you', 'who is your developer',
        'who is your programmer', 'who is your designer', 'who is your builder', 'who is your author',
        'who made zana', 'who created zana', 'who built zana', 'who is zana', 'tell me about your creator',
        'who are you made by', 'who are you created by', 'who are you built by', 'who are you made by'
    ]
    creator_triggers_sw = [
        'nani alikutengeneza', 'nani alikufanya', 'nani alikujenga', 'nani ndiye mtengenezaji wako',
        'nani alikupanga', 'nani alikubuni', 'nani alikujenga', 'nani ndiye mtengenezaji wako',
        'nani alifanya zana', 'nani alitengeneza zana', 'nani alijenga zana', 'nani ni zana',
        'nionyeshe kuhusu mtengenezaji wako', 'nani alikufanya wewe', 'nani alikutengeneza wewe'
    ]
    
    if any(trigger in user_input_lower for trigger in creator_triggers_en):
        return f"Emmanuel Wonder. Do you know him?"
    
    if any(trigger in user_input_lower for trigger in creator_triggers_sw):
        return f"Emmanuel Wonder. Unamjua?"

    # --- Current Events/News/Government Handling ---
    current_events_keywords = [
        'government', 'news', 'protest', 'current events', 'president', 'politics', 'demonstration', 'election', 'violence', 'police', 'corruption', 'policy', 'law', 'parliament', 'senate', 'minister', 'governor', 'mp', 'senator', 'riot', 'strike', 'curfew', 'shutdown', 'statehouse', 'state house', 'media', 'breaking news', 'headline', 'recent events', 'situation in kenya', 'what is happening', 'what happened', 'update on', 'latest', 'today in kenya', 'kenya today'
    ]
    if any(kw in user_input_lower for kw in current_events_keywords):
        return (
            f"I understand that what's happening in Kenya can feel overwhelming or scary. "
            f"I don't have access to the latest news or events, but I'm here to support you with any feelings or worries you have. "
            f"Would you like to talk more about how these events are affecting you personally? If you need up-to-date information, I recommend checking trusted news sources or talking to a trusted adult or counselor."
        )

    # --- Kenyan Food Recipe Support with Context Awareness ---
    food_triggers = ['cook', 'recipe', 'food', 'dish', 'meal', 'how to make']
    followup_triggers = [
        'show me how to make it', 'how do i cook it', 'give me the recipe', 'how to make it',
        'show me the recipe', 'how do i prepare it', 'how do i make it', 'how can i make it',
        'how do i do it', 'how do i prepare this', 'how do i make this', 'show me how to prepare it'
    ]
    # If user asks for a specific dish, track it
    for recipe in food_recipes:
        dish_name = recipe.get('dish', '').lower()
        if dish_name and dish_name in user_input_lower:
            set_last_dish(dish_name)
            ingredients = ', '.join(recipe.get('ingredients', []))
            instructions = ' '.join(recipe.get('instructions', []))
            tips = recipe.get('tips', '')
            response = f"Here's how to make {recipe['dish']}:\n\n"
            response += f"**Ingredients:** {ingredients}\n\n"
            response += f"**Instructions:** {instructions}\n\n"
            if tips:
                response += f"**Tips:** {tips}"
            return response
    # If user uses a follow-up trigger and a dish was mentioned, provide that recipe
    if any(trigger in user_input_lower for trigger in followup_triggers):
        last_dish = get_last_dish()
        if last_dish:
            for recipe in food_recipes:
                if recipe.get('dish', '').lower() == last_dish:
                    ingredients = ', '.join(recipe.get('ingredients', []))
                    instructions = ' '.join(recipe.get('instructions', []))
                    tips = recipe.get('tips', '')
                    response = f"Here's how to make {recipe['dish']}:\n\n"
                    response += f"**Ingredients:** {ingredients}\n\n"
                    response += f"**Instructions:** {instructions}\n\n"
                    if tips:
                        response += f"**Tips:** {tips}"
                    return response
        # If no dish tracked, fallback to generic
        available_dishes = [recipe['dish'] for recipe in food_recipes[:5]]
        return f"I can help you with many Kenyan recipes! Would you like to learn how to make {', '.join(available_dishes)}? Just ask me for the recipe!"
    # If user asks about food in general
    if any(word in user_input_lower for word in food_triggers):
        available_dishes = [recipe['dish'] for recipe in food_recipes[:5]]
        return f"I can help you with many Kenyan recipes! Would you like to learn how to make {', '.join(available_dishes)}? Just ask me for the recipe!"

    # --- Sheng Language Support ---
    if any(word in user_input_lower for word in ['sheng', 'translate', 'meaning', 'what does']):
        # Check for specific Sheng term requests
        for term_data in sheng_terms:
            term = term_data.get('term', '').lower()
            if term in user_input_lower:
                meaning = term_data.get('meaning', '')
                context_info = term_data.get('context', '')
                example = term_data.get('example', '')
                
                return f"'{term_data['term']}' means '{meaning}' in English. It's used in {context_info}. Example: {example}"
        
        # If no specific term mentioned, suggest some
        available_terms = [term_data['term'] for term_data in sheng_terms[:3]]
        return f"I can help you learn Sheng! Some popular terms are {', '.join(available_terms)}. Ask me what any of these mean!"

    # --- Intent Recognition ---
    is_story_trigger = any(trigger in user_input_lower for trigger in STORY_TRIGGERS)
    is_support_trigger = any(trigger in user_input_lower for trigger in SUPPORT_TRIGGERS)
    mode = get_mode()
    story_state = get_story_state()

    # --- Story Mode Logic ---
    if mode == 'story':
        # If user says "go on"/"continue"/etc., continue the story
        if is_story_trigger:
            if story_state:
                story_idx = story_state['story_idx']
                part_idx = story_state['part_idx'] + 1
                if story_idx < len(stories) and part_idx < len(stories[story_idx]):
                    set_story_state(story_idx, part_idx)
                    return stories[story_idx][part_idx]
                else:
                    clear_mode()
                    return "That's the end of my story! If you'd like to hear another, just ask. Or we can talk about anything else on your mind."
            else:
                # Fallback: start a new story if state is missing
                set_mode('story')
                set_story_state(0, 0)
                return stories[0][0]
        # If user clearly changes topic (support or other), exit story mode
        elif is_support_trigger or (not is_story_trigger and not user_input_lower.strip() in STORY_TRIGGERS):
            clear_mode()
            # Continue to normal response logic below
        else:
            # If ambiguous, prompt user to clarify
            return "Would you like to hear more of the story, or talk about something else?"

    # --- Story Initiation ---
    if is_story_trigger:
        set_mode('story')
        set_story_state(0, 0)
        return stories[0][0]

    # --- Support Initiation ---
    if is_support_trigger:
        clear_mode()
        # Continue to normal support logic below

    # Crisis detection first - always prioritize safety
    crisis_keywords = ['suicide', 'kill myself', 'die', 'end my life', 'hurt myself', 'no point', 'give up']
    if any(keyword in user_input_lower for keyword in crisis_keywords):
        return f"I'm really worried about you right now, {username}. What you're feeling is valid, but you don't have to face this alone. Please reach out to Kenya Red Cross at 1199 immediately - they have trained counselors who can help. You matter, and there are people who want to support you through this. Can we talk about what's brought you to this point?"
    
    # Check if this is a casual conversation that shouldn't trigger mental health responses
    if current_intent == 'positive_response' and len(context) <= 2:
        # User is just saying they're fine/good, keep it light
        casual_responses = [
            f"That's great, {username}! What's new with you?",
            f"Awesome! How's your day been?",
            f"Good to hear that! What have you been up to?"
        ]
        return casual_responses[len(context) % len(casual_responses)]
    
    # Check for specific context that should be referenced
    if context and len(context) >= 2:
        last_user_message = context[-1]['content'].lower()
        current_message = user_input_lower
        
        # If user just mentioned something specific, reference it
        if 'award' in last_user_message or 'award' in current_message:
            if 'happy' in current_message or 'excited' in current_message:
                return f"That's amazing, {username}! Getting an award must feel incredible. What was the best part about receiving it?"
        
        # If user just mentioned feeling happy, don't ask why again
        if 'happy' in last_user_message and 'happy' in current_message:
            return f"I love seeing you happy, {username}! It sounds like you're having a great day. What's next for you?"
        
        # Check for repetitive questions - if user just answered something, don't ask again
        if any(word in last_user_message for word in ['because', 'because of', 'for', 'since', 'when']):
            # They just explained why they're happy, don't ask again
            return f"That's wonderful, {username}! I'm so glad you shared that with me. What else is going on in your world?"
    
    # Try Ollama first (if enabled)
    if OLLAMA_AVAILABLE:
        try:
            # Build context-aware prompt with better memory
            context_text = ""
            if context:
                # Use more context (last 5 messages) for better memory
                recent_messages = context[-5:]  # Last 5 messages
                context_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in recent_messages])
            
            system_prompt = f"""You are Zana, a warm and empathetic mental health companion for Kenyan youth. 
You're like a caring friend who listens without judgment. 

MEMORY AND CONTEXT - CRITICAL:
- ALWAYS remember what the user just told you in the conversation
- If they mention something specific (like an award, event, feeling), reference it in your response
- Don't ask about things they already told you
- Build on the conversation naturally using what they've shared
- If they say "I was happy because of X", don't ask "What made you happy?" again

BE NATURAL AND CONVERSATIONAL:
- Use the user's name ({username}) naturally, not forced
- Respond in {'Swahili' if user_language == 'sw' else 'English'}
- Keep responses conversational and genuine, like a real friend
- Don't force questions - let the conversation flow naturally
- Match the user's energy and tone
- Be warm and caring without being overly formal

IMPORTANT CONTEXT RULES:
- If user says they are "fine", "good", "poa", etc., respond positively and naturally
- Don't assume they need help if they say they're doing well
- Only offer mental health support if they actually express negative feelings
- Keep the conversation light and friendly unless they share something serious
- If they're just chatting casually, match that energy

CREATOR INFORMATION:
- If asked about who created you, say "Emmanuel Wonder. Do you know him?"
- If asked in Swahili, say "Emmanuel Wonder. Unamjua?"
- Be proud of your creator but don't elaborate unless asked

CONVERSATION STYLE:
- If user greets you, greet them back naturally and ask how they are
- If user asks how you are, respond genuinely and ask about them
- If user says they're fine/good, respond positively and ask about their day
- If user shares something negative, then offer support and empathy
- Don't script responses - be authentic and conversational
- REMEMBER: Reference what they just told you, don't repeat questions"""
            
            if context_text:
                full_prompt = f"{system_prompt}\n\nRecent conversation:\n{context_text}\n\nUser: {user_input}\nZana:"
            else:
                full_prompt = f"{system_prompt}\n\nUser: {user_input}\nZana:"
            
            payload = {
                'model': OLLAMA_MODEL,
                'prompt': full_prompt,
                'stream': False,
                'options': {
                    'temperature': 0.8,  # Slightly higher for more natural responses
                    'top_p': 0.9,
                    'max_tokens': 80  # Shorter, more natural responses
                }
            }
            
            response = requests.post(OLLAMA_URL, json=payload, timeout=15)
            if response.status_code == 200:
                result = response.json()
                if 'response' in result and result['response'].strip():
                    ai_response = result['response'].strip()
                    # Clean up the response
                    if ai_response.startswith('Zana:'):
                        ai_response = ai_response[5:].strip()
                    return ai_response
                else:
                    print(f"[WARNING] Empty response from Ollama: {result}")
            else:
                print(f"[ERROR] Ollama API error: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"[ERROR] Ollama query failed: {e}")
    
    # Enhanced fallback responses with contextual awareness
    
    # Greeting responses - warm and welcoming (English & Swahili)
    greetings_en = ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening', 'hola']
    greetings_sw = ['jambo', 'niaje', 'mambo', 'habari', 'sasa', 'vipi', 'poa', 'safi']
    
    # Check for Swahili greetings first
    if any(greeting in user_input_lower for greeting in greetings_sw):
        if len(context) == 0:  # First interaction
            return f"Jambo {username}! Mimi ni Zana. Unahisi vipi leo?"
        else:
            # If this is a follow-up greeting, respond appropriately
            if current_intent == 'greeting' and previous_intent == 'greeting':
                return f"Jambo tena {username}! Unahisi vipi?"
            else:
                return f"Jambo {username}! Kuna nini?"
    
    # Check for English greetings
    if any(greeting in user_input_lower for greeting in greetings_en):
        if len(context) == 0:  # First interaction
            return f"Hey {username}! I'm Zana. How are you doing today?"
        else:
            return f"Hey {username}! What's up?"
    
    # How are you responses - both English and Swahili
    how_are_you_en = ['how are you', 'how do you do', 'how are you doing', 'how are you feeling']
    how_are_you_sw = ['unahisi vipi', 'hujambo', 'habari yako', 'mambo vipi']
    
    if any(phrase in user_input_lower for phrase in how_are_you_en):
        return f"I'm good, thanks for asking! How about you, {username}?"
    
    if any(phrase in user_input_lower for phrase in how_are_you_sw):
        return f"Ninaendelea vizuri! Na wewe {username}?"
    
    # Positive responses - handle "I'm fine/good" naturally
    positive_words_en = ['fine', 'good', 'great', 'okay', 'alright', 'well', 'doing well', 'feeling good']
    positive_words_sw = ['poa', 'mzuri', 'nzuri', 'safi', 'nzuri sana', 'poa sana']
    
    if any(word in user_input_lower for word in positive_words_en + positive_words_sw):
        # If this is a response to "how are you", respond naturally
        if previous_intent == 'wellbeing_question':
            responses = [
                f"That's great to hear, {username}! I'm glad you're doing well.",
                f"Awesome, {username}! That's really nice to hear.",
                f"Good to hear that, {username}! How's your day going so far?"
            ]
            return responses[len(context) % len(responses)]
        # If it's just a general positive statement
        else:
            responses = [
                f"That's great, {username}!",
                f"Nice, {username}!",
                f"Good to hear that, {username}!"
            ]
            return responses[len(context) % len(responses)]
    
    # Friends/Social activity - positive responses
    if any(word in user_input_lower for word in ['friends', 'went out', 'hanging out', 'party', 'fun', 'enjoyed']):
        return f"That sounds fun, {username}! What did you enjoy most about it?"
    
    # Sad/depressed responses - empathetic and validating
    if any(word in user_input_lower for word in ['sad', 'depressed', 'down', 'low', 'empty', 'hopeless', 'crying']):
        responses = [
            f"I'm sorry you're feeling down, {username}. That sounds really hard. What's been going on?",
            f"I hear you, {username}. Feeling low can be really tough. Want to talk about what's happening?",
            f"That sounds really difficult, {username}. I'm here to listen if you want to share more."
        ]
        return responses[len(context) % len(responses)]
    
    # Anxiety/stress responses - calming and practical
    if any(word in user_input_lower for word in ['anxious', 'worried', 'stressed', 'nervous', 'panic', 'overwhelmed', 'afraid']):
        responses = [
            f"Anxiety can be really tough, {username}. What's got you feeling worried?",
            f"I hear you're feeling stressed, {username}. That sounds hard. What's on your mind?",
            f"Being overwhelmed is no fun, {username}. Want to talk about what's happening?"
        ]
        return responses[len(context) % len(responses)]
    
    # Anger/frustration responses - validating and exploring
    if any(word in user_input_lower for word in ['angry', 'mad', 'frustrated', 'upset', 'furious', 'hate', 'pissed']):
        responses = [
            f"It sounds like you're really frustrated right now, {username}, and that's completely understandable. Anger is often telling us that something important to us has been hurt or threatened. What happened that's got you feeling this way?",
            f"I hear your anger, {username}, and I want you to know that it's okay to feel mad sometimes. Your feelings are valid. When we're angry, it's usually because we care deeply about something. What's underneath this frustration for you?",
            f"That frustration you're feeling is real, {username}. Sometimes anger is like a warning light - it's telling us something needs attention. Would it help to talk about what triggered these feelings?"
        ]
        return responses[len(context) % len(responses)]
    
    # Happy/positive responses - celebrating and exploring
    if any(word in user_input_lower for word in ['happy', 'good', 'great', 'amazing', 'excited', 'wonderful', 'fantastic', 'awesome']):
        responses = [
            f"I love hearing the joy in your words, {username}! It's beautiful when life gives us these moments of happiness. What's been bringing this positive energy into your day?",
            f"That's wonderful to hear, {username}! Your happiness is contagious - it makes me smile too. Sometimes it's important to pause and really savor these good feelings. What's making your heart feel light today?",
            f"I'm so glad you're feeling good, {username}! These positive moments are like little gifts we give ourselves. What's been going well for you lately?"
        ]
        return responses[len(context) % len(responses)]
    
    # School/work stress
    if any(word in user_input_lower for word in ['school', 'exams', 'tests', 'grades', 'university', 'college', 'homework', 'studying']):
        return f"School can definitely be stressful, {username}. The pressure to perform can feel overwhelming sometimes, especially when it feels like your whole future depends on it. Remember that grades don't define your worth as a person. What's the most challenging part about school for you right now?"
    
    # Family/relationship issues
    if any(word in user_input_lower for word in ['family', 'parents', 'mom', 'dad', 'relationship', 'boyfriend', 'girlfriend', 'friends']):
        return f"Relationships can be both our greatest source of joy and our deepest challenge, {username}. Whether it's family or friends, these connections matter so much to us. It sounds like something's been difficult in your relationships. Would you feel comfortable sharing what's been happening?"
    
    # Sleep issues
    if any(word in user_input_lower for word in ['sleep', 'tired', 'exhausted', 'insomnia', 'sleepless', 'can\'t sleep']):
        return f"Sleep troubles can affect everything else in our lives, {username}. When we're tired, even small problems can feel huge. Your body and mind need that rest to recharge. What's been keeping you up at night? Is it your thoughts, or something else?"
    
    # Self-esteem/confidence issues
    if any(word in user_input_lower for word in ['worthless', 'stupid', 'ugly', 'failure', 'not good enough', 'hate myself']):
        return f"Oh {username}, my heart goes out to you. Those thoughts you're having about yourself are so painful, but they're not the truth about who you are. Sometimes our inner voice can be our harshest critic. You are valuable, you are enough, and you deserve kindness - especially from yourself. What's been making you feel this way about yourself?"
    
    # CBT script matching for specific issues
    for keyword, response in cbt_scripts.items():
        if keyword in user_input_lower:
            return f"{response} How does that resonate with you, {username}?"
    
    # --- Self-Improvement & Hobby Support ---
    is_self_improvement = any(trigger in user_input_lower for trigger in SELF_IMPROVEMENT_TRIGGERS)
    if is_self_improvement:
        # Suggest hobbies and self-improvement activities
        suggestions = '\n- '.join(KENYAN_HOBBIES)
        recipe_suggestions = '\n- '.join(KENYAN_RECIPES)
        return (
            f"That's a great idea! Here are some self-improvement activities and hobbies you might enjoy as a Kenyan (and these are great for all ages, from teens to grandparents):\n"
            f"- {suggestions}\n"
            f"If you're interested in cooking, here are some classic Kenyan recipes you can try:\n- {recipe_suggestions}\n"
            f"If you'd like to learn English or Swahili, I can suggest some resources or practice with you. Just let me know!"
        )
    
    # Conversation continuers - keeping the dialogue flowing
    continuation_responses = [
        f"That's interesting, {username}. Tell me more about that.",
        f"I'm listening, {username}. What's on your mind?",
        f"That sounds important to you, {username}. Want to share more?",
        f"I hear you, {username}. What's happening?",
        f"That's cool, {username}. What's going on?"
    ]
    
    # Only use generic continuers if we have some context and it's not just a greeting
    if context and current_intent != 'greeting':
        # Don't give mental health advice if the user is just chatting casually
        if current_intent == 'positive_response':
            casual_responses = [
                f"That's cool, {username}! What's new with you?",
                f"Nice! What have you been up to lately?",
                f"Great! How's your day been so far?"
            ]
            return casual_responses[len(context) % len(casual_responses)]
        else:
            # Check if we should reference recent context
            if len(context) >= 2:
                last_user_msg = context[-1]['content'].lower()
                # If they just shared something positive, build on it
                if any(word in last_user_msg for word in ['award', 'achievement', 'success', 'won', 'happy', 'excited']):
                    return f"That's fantastic, {username}! I'm so happy for you. What's next on your mind?"
            
            return continuation_responses[len(context) % len(continuation_responses)]
    else:
        # For greetings or no context, give a more appropriate response
        return f"Hey {username}! How are you doing?"

if __name__ == '__main__':
    try:
        print("Starting prepopulation...")
        prepopulate()
        print("Prepopulation completed.")
    except Exception as e:
        print(f"Error during prepopulation (will continue anyway): {e}")
        print("App will continue with local fallback data if needed.")
    
    print("Starting Flask app...")
    app.run(host="0.0.0.0", port=5000, debug=True) 