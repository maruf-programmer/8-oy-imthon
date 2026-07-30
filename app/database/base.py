# Barcha modellar Alembic yoki dastur ishga tushganda yaratilishi uchun ushbu faylda yig'iladi
from app.database.connection import Base
from app.models.user import User, TeacherProfile
from app.models.course import Course, Video
from app.models.comment import Comment
from app.models.purchase import Purchase
from app.models.freelance import FreelanceVacancy, FreelanceCV
