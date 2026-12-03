Glass Music - Android project
1) Upload this whole folder to a new GitHub repo (keep the .github folder).
2) Actions tab -> Build APK -> Run workflow.
3) Download the 'GlassMusic-apk' artifact, unzip, install app-debug.apk.
   (Each cloud build is signed with a fresh key: uninstall the old build first.)
Or open the 'android' folder in Android Studio -> Build > Build APK(s).
On first launch, tap Get Started -> allow music access -> every audio file of 2 min or longer is added automatically.
Edit the UI in android/app/src/main/assets/index.html (same file as Glass_Music_App.html).
