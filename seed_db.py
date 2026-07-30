import asyncio
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.database.base import Base
from app.models.user import User, TeacherProfile
from app.models.course import Course, Video
from app.models.freelance import FreelanceCV, FreelanceVacancy
from app.core.security import get_password_hash

# DATABASE CONNECTION URL
DATABASE_URL = "sqlite+aiosqlite:///./course.db"

async def main():
    print("Bazani qayta qurish va yangilash boshlandi...")
    
    # 1. Dvigatelni yaratish
    engine = create_async_engine(DATABASE_URL, echo=True)
    async_session = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    
    # 2. Mavjud jadvallarni o'chirish va qaytadan yaratish
    async with engine.begin() as conn:
        print("Eski jadvallar o'chirilmoqda...")
        await conn.run_sync(Base.metadata.drop_all)
        print("Yangi jadvallar yaratilmoqda...")
        await conn.run_sync(Base.metadata.create_all)
    
    # 3. Ma'lumotlarni kiritish
    async with async_session() as session:
        # A) Foydalanuvchilar (Users) yaratish
        users_data = [
            {"username": "admin", "full_name": "Tizim Administratori", "roles": ["superadmin"], "pwd": "adminpass"},
            {"username": "teacher", "full_name": "Sherzod Qodirov", "roles": ["teacher"], "pwd": "password123"},
            {"username": "abbos", "full_name": "Abbos Aliyev", "roles": ["freelancer"], "pwd": "password123"},
            {"username": "zarina", "full_name": "Zarina Tursunova", "roles": ["freelancer"], "pwd": "password123"},
            {"username": "dilnoza", "full_name": "Dilnoza Rahimova", "roles": ["freelancer"], "pwd": "password123"},
            {"username": "sardor", "full_name": "Sardor Kamolov", "roles": ["freelancer"], "pwd": "password123"},
            {"username": "nigora", "full_name": "Nigora Karimova", "roles": ["freelancer"], "pwd": "password123"},
            {"username": "nodir", "full_name": "Nodir Alimov", "roles": ["freelancer"], "pwd": "password123"},
            {"username": "javohir", "full_name": "Javohir Toshpo'latov", "roles": ["employer"], "pwd": "password123"},
            {"username": "employer", "full_name": "Artel HR Bo'limi", "roles": ["employer"], "pwd": "password123"}
        ]
        
        db_users = {}
        for u in users_data:
            user_obj = User(
                username=u["username"],
                phone=f"+99890123{len(db_users):02d}45",
                email=f"{u['username']}@gmail.com",
                hashed_password=get_password_hash(u["pwd"]),
                full_name=u["full_name"],
                roles=u["roles"]
            )
            session.add(user_obj)
            db_users[u["username"]] = user_obj
            
        await session.flush()
        
        # B) O'qituvchilar profillarini yaratish
        teachers_list_data = [
            {
                "username": "teacher",
                "specialty": "Python Senior Developer & Architect",
                "exp": 7,
                "bio": "Backend dasturlash bo'yicha 7 yillik tajribaga ega mutaxassis.",
                "age": 28,
                "phone": "+998909876543",
                "address": "Toshkent sh., Chilonzor tumani",
                "tg": "@sherzod_qodirov"
            },
            {
                "username": "dilnoza",
                "specialty": "Frontend Next.js & React Developer",
                "exp": 2,
                "bio": "Zamonaviy veb va interaktiv foydalanuvchi interfeyslarini yaratish bo'yicha mutaxassis.",
                "age": 20,
                "phone": "+998905554433",
                "address": "Toshkent sh., Yunusobod",
                "tg": "@dilnoza_dev"
            },
            {
                "username": "zarina",
                "specialty": "UI/UX Designer & Product Mentor",
                "exp": 3,
                "bio": "Figma va foydalanuvchi tajribasini (UX) loyihalash bo'yicha ekspert.",
                "age": 21,
                "phone": "+998908887766",
                "address": "Toshkent sh., Mirzo Ulug'bek",
                "tg": "@zarina_design"
            },
            {
                "username": "abbos",
                "specialty": "Python & Django/FastAPI Instructor",
                "exp": 4,
                "bio": "Telegram botlar va asinxron backend arxitekturasi bo'yicha amaliyotchi.",
                "age": 23,
                "phone": "+998909876543",
                "address": "Toshkent sh., Sergeli",
                "tg": "@abbos_dev"
            }
        ]

        db_teacher_profiles = {}
        for tp in teachers_list_data:
            user_obj = db_users[tp["username"]]
            # Add teacher role if not present
            roles_list = list(user_obj.roles or [])
            if "teacher" not in roles_list:
                roles_list.append("teacher")
                user_obj.roles = roles_list
                session.add(user_obj)

            teacher_profile = TeacherProfile(
                user_id=user_obj.id,
                specialty=tp["specialty"],
                experience_years=tp["exp"],
                bio=tp["bio"],
                age=tp["age"],
                phone=tp["phone"],
                address=tp["address"],
                telegram_username=tp["tg"]
            )
            session.add(teacher_profile)
            db_teacher_profiles[tp["username"]] = teacher_profile

        await session.flush()
        teacher_profile = db_teacher_profiles["teacher"]
        dilnoza_teacher_profile = db_teacher_profiles["dilnoza"]
        zarina_teacher_profile = db_teacher_profiles["zarina"]
        
        # C) Kurslarni qo'shish
        courses_data = [
            {
                "teacher_id": teacher_profile.id,
                "title": "FastAPI Asinxron Loyihalar",
                "price": 150000.0,
                "description": {
                    "Kurs haqida": "FastAPI asinxron dasturlash, SQLAlchemy 2.0 va Celery/Redis asosi.",
                    "Mundarija": "1. Kirish, 2. Bazalar, 3. Asinxron darslar, 4. Orqa fondagi vazifalar, 5. Deploy",
                    "Talablar": "Python dasturlash asoslari va Obyektga yo'naltirilgan dasturlash (OOP)."
                }
            },
            {
                "teacher_id": teacher_profile.id,
                "title": "Python Dasturlash Asoslari",
                "price": 0.0,
                "description": {
                    "Kurs haqida": "Boshlovchilar uchun noldan Python dasturlash tili asoslari.",
                    "Mundarija": "1. O'zgaruvchilar, 2. Shart operatorlari, 3. Looplar, 4. Funksiyalar, 5. Algoritmlar",
                    "Kurs kimlar uchun": "Dasturlashga qiziqqan har qanday yangi boshlovchi uchun."
                }
            },
            {
                "teacher_id": dilnoza_teacher_profile.id,
                "title": "Frontend Next.js Noldan Mutaxassislikkacha",
                "price": 200000.0,
                "description": {
                    "Kurs haqida": "Dilnoza Rahimova tomonidan noldan zamonaviy Next.js va React loyihalar qurish amaliyoti.",
                    "Mundarija": "1. React Hooks, 2. Next.js Routing, 3. TailwindCSS & Glassmorphism, 4. API Integration",
                    "Talablar": "HTML, CSS va JS boshlang'ich bilimlar."
                }
            },
            {
                "teacher_id": zarina_teacher_profile.id,
                "title": "Figma UI/UX Dizayn Masterclass",
                "price": 180000.0,
                "description": {
                    "Kurs haqida": "Zarina Tursunova bilan veb va mobil ilovalar dizaynini noldan professional darajada o'rganing.",
                    "Mundarija": "1. Figma asoslari, 2. Auto Layout & Components, 3. Prototyping, 4. UX Research",
                    "Talablar": "Kompyuter savodxonligi va kompozitsiya qiziqishi."
                }
            }
        ]
        
        db_courses = []
        for c in courses_data:
            course_obj = Course(
                teacher_id=c["teacher_id"],
                title=c["title"],
                price=c["price"],
                description=c["description"],
                status=True
            )
            session.add(course_obj)
            db_courses.append(course_obj)
            
        await session.flush()
        
        # D) Kurslarga videolarni qo'shish
        videos_data = [
            # FastAPI
            {"course_id": db_courses[0].id, "title": "1-dars. Kirish va loyiha papka tuzilmasi", "google_drive_link": "https://drive.google.com/file/d/1abc123-xyz_mock/preview", "is_locked": False, "order": 1},
            {"course_id": db_courses[0].id, "title": "2-dars. FastAPI asosiy yo'nalishlar (Routers)", "google_drive_link": "https://drive.google.com/file/d/1def456-xyz_mock/preview", "is_locked": False, "order": 2},
            {"course_id": db_courses[0].id, "title": "3-dars. PostgreSQL asinxron ulanish", "google_drive_link": "https://drive.google.com/file/d/1ghi789-xyz_mock/preview", "is_locked": True, "order": 3},
            {"course_id": db_courses[0].id, "title": "4-dars. Redis va keshlar bilan ishlash", "google_drive_link": "https://drive.google.com/file/d/1jkl012-xyz_mock/preview", "is_locked": True, "order": 4},
            {"course_id": db_courses[0].id, "title": "5-dars. Celery orqali asinxron vazifalar", "google_drive_link": "https://drive.google.com/file/d/1mno345-xyz_mock/preview", "is_locked": True, "order": 5},
            # Python Basics
            {"course_id": db_courses[1].id, "title": "1-dars. Kirish va o'rnatish", "google_drive_link": "https://drive.google.com/file/d/1abc123-xyz_mock/preview", "is_locked": False, "order": 1},
            {"course_id": db_courses[1].id, "title": "2-dars. O'zgaruvchilar va ma'lumot turlari", "google_drive_link": "https://drive.google.com/file/d/1def456-xyz_mock/preview", "is_locked": False, "order": 2},
            {"course_id": db_courses[1].id, "title": "3-dars. Shart operatorlari (if-else)", "google_drive_link": "https://drive.google.com/file/d/1ghi789-xyz_mock/preview", "is_locked": False, "order": 3},
            {"course_id": db_courses[1].id, "title": "4-dars. For va while tsikllari", "google_drive_link": "https://drive.google.com/file/d/1jkl012-xyz_mock/preview", "is_locked": False, "order": 4},
            {"course_id": db_courses[1].id, "title": "5-dars. Funksiyalar bilan ishlash", "google_drive_link": "https://drive.google.com/file/d/1mno345-xyz_mock/preview", "is_locked": False, "order": 5}
        ]
        
        for v in videos_data:
            vid_obj = Video(
                course_id=v["course_id"],
                title=v["title"],
                google_drive_link=v["google_drive_link"],
                is_locked=v["is_locked"],
                order=v["order"],
                price=0.0
            )
            session.add(vid_obj)
            
        # E) Freelancerlar Rezyumelari (CVs) - TEGLARI BILAN!
        # counts targets: Tajribasiz: 2, Ayollar: 3, Erkaklar: 3, Talabalar: 3, Smenali: 2.
        cvs_data = [
            {
                "username": "abbos",
                "full_name": "Abbos Aliyev",
                "age": 23,
                "phone": "+998909876543",
                "tg": "@abbos_dev",
                "specialty": "Python Backend Developer",
                "salary": "$600",
                "exp": "2 yil",
                "prev_work": "Telegram botlar, Django va FastAPI loyihalari.\n#tags: [Jins: Erkak, Smenali]"
            },
            {
                "username": "zarina",
                "full_name": "Zarina Tursunova",
                "age": 21,
                "phone": "+998908887766",
                "tg": "@zarina_design",
                "specialty": "UI/UX Designer",
                "salary": "$800",
                "exp": "1 yil",
                "prev_work": "Figma yordamida veb va mobil ilovalar dizayni.\n#tags: [Jins: Ayol]"
            },
            {
                "username": "dilnoza",
                "full_name": "Dilnoza Rahimova",
                "age": 20,
                "phone": "+998905554433",
                "tg": "@dilnoza_dev",
                "specialty": "Frontend Developer (Next.js)",
                "salary": "$400",
                "exp": "Tajriba yo'q",
                "prev_work": "HTML, CSS, JS o'rganilgan va 2 ta o'quv loyihasi bor.\n#tags: [Jins: Ayol, Talaba]"
            },
            {
                "username": "sardor",
                "full_name": "Sardor Kamolov",
                "age": 22,
                "phone": "+998904443322",
                "tg": "@sardor_mobile",
                "specialty": "Flutter Mobile Developer",
                "salary": "$700",
                "exp": "2 yil",
                "prev_work": "Android va iOS ilovalarini ishlab chiqish.\n#tags: [Jins: Erkak, Talaba]"
            },
            {
                "username": "nigora",
                "full_name": "Nigora Karimova",
                "age": 19,
                "phone": "+998903332211",
                "tg": "@nigora_copy",
                "specialty": "Professional Copywriter",
                "salary": "$300",
                "exp": "Tajriba yo'q",
                "prev_work": "O'zbek va rus tillarida chiroyli matnlar va maqolalar yozaman.\n#tags: [Jins: Ayol, Tajribasiz, Talaba]"
            },
            {
                "username": "nodir",
                "full_name": "Nodir Alimov",
                "age": 25,
                "phone": "+998901112233",
                "tg": "@nodir_qa",
                "specialty": "QA Engineer (Manual/Automation)",
                "salary": "$500",
                "exp": "3 yil",
                "prev_work": "Veb va mobil ilovalarni testlash, bug reports.\n#tags: [Jins: Erkak, Smenali]"
            }
        ]
        
        for c in cvs_data:
            cv_obj = FreelanceCV(
                user_id=db_users[c["username"]].id,
                full_name=c["full_name"],
                age=c["age"],
                phone=c["phone"],
                telegram_username=c["tg"],
                specialty=c["specialty"],
                expected_salary=c["salary"],
                previous_work=c["prev_work"],
                experience=c["exp"]
            )
            session.add(cv_obj)
            
        # F) Freelance Vacancies (Ish e'lonlari) - TEGLARI BILAN!
        # counts targets: Tajribasiz: 2, Ayollar: 2, Erkaklar: 2, Talabalar: 2, Smenali: 2.
        vacancies_data = [
            {
                "username": "javohir",
                "client": "Javohir Toshpo'latov",
                "phone": "+998901234567",
                "tg": "@javohir_employer",
                "desc": "FastAPI asinxron loyihamiz uchun ma'lumotlar bazasini optimallashtiradigan va yangi asinxron endpointlar yozadigan frilanser kerak.\n#tags: [Format: Online, Jins: Erkak, Tajribasiz]",
                "price": "5,000,000 UZS"
            },
            {
                "username": "employer",
                "client": "Artel MChJ (HR bo'limi)",
                "phone": "+998901112233",
                "tg": "@artel_jobs",
                "desc": "Kompaniyamizning ijtimoiy tarmoqdagi sahifalarini yuritish uchun kreativ dizayner/SMM menejer (faqat ayol kishi) kerak.\n#tags: [Format: Office, Jins: Ayol, Smenali]",
                "price": "4,000,000 UZS"
            },
            {
                "username": "javohir",
                "client": "Bobur Mirzayev",
                "phone": "+998904567890",
                "tg": "@bobur_biz",
                "desc": "FastAPI va aiogram orqali telegram do'kon boti yozib beruvchi talaba dasturchi qidirilmoqda.\n#tags: [Format: Online, Jins: Erkak, Talaba]",
                "price": "2,000,000 UZS"
            },
            {
                "username": "employer",
                "client": "Book.uz do'koni",
                "phone": "+998905556677",
                "tg": "@book_uz",
                "desc": "Kutubxonadagi kitoblar tavsiflarini saytga joylash uchun matn yozuvchi talaba qiz qidirilmoqda. Tajriba shart emas.\n#tags: [Format: Online, Jins: Ayol, Talaba, Tajribasiz]",
                "price": "3,000,000 UZS"
            },
            {
                "username": "javohir",
                "client": "Express24 kuryerlik xizmati",
                "phone": "+998909998877",
                "tg": "@express24_hr",
                "desc": "Kechki va tungi vaqtlarda mijozlar qo'ng'irog'iga javob beradigan smenali call-center operatori kerak.\n#tags: [Format: Office, Smenali]",
                "price": "6,000,000 UZS"
            }
        ]
        
        for v in vacancies_data:
            vac_obj = FreelanceVacancy(
                user_id=db_users[v["username"]].id,
                client_name=v["client"],
                phone=v["phone"],
                telegram_username=v["tg"],
                description=v["desc"],
                price=v["price"]
            )
            session.add(vac_obj)
            
        await session.commit()
        print("Ma'lumotlar bazasiga barcha yangi o'quv hisoblari va Cloz.uz tegli ma'lumotlari muvaffaqiyatli yuklandi!")

if __name__ == "__main__":
    asyncio.run(main())
