# 🎒 התיק שלי – My School Bag

אפליקציית PWA בעברית (RTL) שקוראת את מערכת השעות **האמיתית** של כיתה ג3 מאתר בית הספר,
מנווטת אוטומטית לשבוע הנכון, ובונה רשימת ציוד לתיק עם תיבות סימון.

## הפעלה ב-Windows (PowerShell)
```powershell
cd my-school-bag
powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1   # פעם אחת
powershell -ExecutionPolicy Bypass -File .\start_windows.ps1   # כל הפעלה
```
- מחשב: http://localhost:8000
- טלפון באותה רשת Wi-Fi: הכתובת שמודפסת (‎http://<IP>:8000‎). אם החומת אש שואלת – לאשר רשת פרטית.
- התקנה כאפליקציה ("הוסף למסך הבית") עם Service Worker דורשת HTTPS או localhost.
  לטלפון אפשר לפרסם את השרת עם HTTPS (למשל Cloudflare Tunnel / שרת ענן).

## בדיקה מול האתר האמיתי
```powershell
cd backend
.\.venv\Scripts\python.exe tools\live_check.py
.\.venv\Scripts\python.exe tools\live_check.py 2026-12-22
```
מדפיס PASS/FAIL לכל שלב: מציאת הטבלה, השבוע המוצג, לחיצות "שבוע הבא/קודם", השיעורים והרשימה.

## בדיקות יחידה (ללא אינטרנט)
```powershell
cd backend
.\.venv\Scripts\python.exe tests\test_core.py
```

## איך זה עובד
| שלב | מימוש |
|---|---|
| תאריך | Asia/Jerusalem. בשבת → יום ראשון הקרוב |
| שבוע | נקרא מתאריכי כותרות הטבלה באתר (לא מניחים). לוחצים "שבוע הבא"/"שבוע קודם" עד שהשבוע תואם (עד 12 צעדים) |
| לא פורסם | אם האתר לא מתקדם לשבוע המבוקש, או שהשבוע ריק → "מערכת השעות לשבוע הבא עדיין לא פורסמה" |
| חופש | רק אם באתר כתוב במפורש (חופש/חג/אין לימודים). יום ריק ≠ חופש |
| חילוץ | Playwright (Chromium) + BeautifulSoup, כולל iframes. שדות: נושא השיעור / אמצעי / שיעורי בית / הערות |
| ציוד | פיצול "אמצעי:" לפריטים, איחוד כפילויות, 5 קטגוריות. כל פריט שומר את הטקסט המקורי |
| ציוד קבוע | ⚙️ הגדרות הורה – נשמר בטלפון, מוצג בנפרד |
| עדכון | מטמון שרת 10 דק'; האפליקציה בודקת כל 10 דק' ובחזרה לאפליקציה, ומתריעה אם המערכת השתנתה |

## הגדרות (משתני סביבה)
`MSB_SCHOOL_URL`, `MSB_CACHE_TTL`, `MSB_MAX_WEEK_STEPS`, `MSB_HEADLESS=0` (לראות את הדפדפן בזמן ניווט), `MSB_USE_BROWSER=0`.

## Frontend
React + TypeScript ב-`frontend/src`. גרסה בנויה מוכנה ב-`frontend/dist` (לא צריך Node).
לבנייה מחדש: `cd frontend; npm install; npm run build`.
