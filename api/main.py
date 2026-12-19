from fastapi import FastAPI

from api.routers import auth, habits

app = FastAPI(title="Habit Tracker")
app.include_router(auth.router)
app.include_router(habits.router)
