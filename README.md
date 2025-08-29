# ZanaBot - Mental Health Support for Kenyan Youth

**Built by [Your Name] for Kenyan youth mental health (Strathmore University)**

A complete, offline web-based prototype for ZanaBot, an AI chatbot for mental health support for Kenyan youth (13–24). This prototype is designed for rapid development with minimal features due to time constraints.

## Features

- **User Sign-In**: Offline validation with pre-populated users
- **AI-Driven Mood Tracking**: Keyword-based mood analysis
- **Query Processing**: CBT responses and crisis detection
- **Content Updates**: Admin interface for CBT script management
- **Offline Operation**: Uses Firebase Local Emulator Suite or local JSON stubs

## Quick Start

### Prerequisites
- Python 3.8 or higher
- Node.js (for Firebase emulator)

### Configuration Setup

1. **Copy example configuration files:**
   ```bash
   cp firebase.example.json firebase.json
   cp .firebaserc.example .firebaserc
   cp firebase-adminsdk.example.json zanabot-firebase-adminsdk.json
   ```

2. **Update configuration files with your Firebase project details:**
   - Edit `firebase.json` with your project configuration
   - Edit `.firebaserc` with your Firebase project ID
   - Edit `zanabot-firebase-adminsdk.json` with your service account credentials

### Installation

1. **Install Python packages:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Install Firebase CLI (optional, for emulator):**
   ```bash
   npm install -g firebase-tools
   ```

3. **Start Firebase Emulator (optional):**
   ```bash
   firebase init emulators
   firebase emulators:start --only firestore
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

5. **Access the application:**
   - Open [http://localhost:5000](http://localhost:5000) in your browser

## Demo Credentials

### Youth User
- Username: `user1`
- Password: `pass1`

### Admin User
- Username: `admin1`
- Password: `adminpass`

## Demo Steps

1. **Sign-In Test:**
   - Use youth credentials → Redirected to chat interface
   - Use admin credentials → Redirected to admin interface

2. **Mood Tracking:**
   - Enter mood (e.g., "I'm sad") → Mood logged as "negative"
   - Enter mood (e.g., "I'm happy") → Mood logged as "positive"

3. **Query Processing:**
   - Enter "I feel anxious" → "Try deep breathing for a few minutes."
   - Enter "I want to die" → Crisis hotline message (Kenya Red Cross 1199)

4. **Admin Content Update:**
   - Add new CBT script → Success message displayed

## File Structure

```
zanabot/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── templates/
│   ├── index.html        # Sign-in page
│   ├── chat.html         # Youth chat interface
│   └── admin.html        # Admin content update
├── static/
│   └── styles.css        # Responsive CSS styles
└── data/
    ├── mood_dataset.json     # Mood keywords (50+ entries)
    ├── cbt_scripts.json      # CBT responses (20 entries)
    ├── users.json            # Auto-generated user data
    ├── cbt_scripts_db.json   # Auto-generated CBT database
    └── moodlog.json          # Auto-generated mood logs
```

## Technical Details

### AI Simulation
- **Mood Analysis**: Keyword-based using `mood_dataset.json`
- **CBT Responses**: Pre-defined scripts from `cbt_scripts.json`
- **Crisis Detection**: Keywords trigger Kenya Red Cross hotline

### Database
- **Primary**: Firebase Local Emulator Suite (Firestore)
- **Fallback**: Local JSON files for offline operation
- **Collections**: Users, MoodLog, CBTScripts

### Security Features
- Session-based authentication
- Role-based access control (youth/admin)
- Input validation and sanitization

## Academic Integration

This prototype supports Chapter 4 OOAD diagrams:
- **Use Case**: Sign In, Track Mood
- **Class**: User, MoodLog, CBTScript
- **Activity**: Mood Tracking
- **Sequence**: Mood Interaction
- **Schema**: Firestore collections
- **Wireframes**: UI templates

## Limitations (Designed for Short Development Period)

- No professional dashboards
- No cloud syncing
- No advanced security (two-factor authentication)
- No full English/Swahili AI
- No real-time collaboration

## Support

For technical issues or questions about the prototype, refer to the code comments and inline documentation.

---

**Note**: This is a prototype designed for academic demonstration. For production use, additional security, scalability, and professional features would be required. 