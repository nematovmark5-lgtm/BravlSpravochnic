import sys
import os
import random
import math
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QLabel, QScrollArea, QFrame, QPushButton,
                               QStackedWidget, QGraphicsDropShadowEffect, QGraphicsScene, 
                               QGraphicsView, QGraphicsPixmapItem)
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint, QTimer, QRectF, QTime
from PySide6.QtGui import QPixmap, QFont, QIcon, QColor, QPalette, QKeyEvent, QPainter





class GameScene(QGraphicsScene):
    def __init__(self):
        super().__init__()
        self.setSceneRect(0, 0, 800, 600)
        
        # Загрузка изображений бравлеров
        self.player_image = self.load_brawler_image("brawler1.jpg")
        self.enemy_image = self.load_brawler_image("brawler2.jpg")
        
        # Создаем игрока - размещаем в центре нижней части экрана
        self.player = QGraphicsPixmapItem(self.player_image)
        self.player.setPos(370, 500)  # Центрируем по горизонтали
        self.addItem(self.player)
        
        # Жизни игрока
        self.player_health = 100
        self.max_health = 100
        
        # Создаем врагов
        self.enemies = []
        self.enemy_timer = QTimer()
        self.enemy_timer.timeout.connect(self.spawn_enemy)
        self.enemy_timer.start(2000)
        
        # Создаем снаряды
        self.bullets = []
        self.enemy_bullets = []
        
        # Создаем фон (похожий на Brawl Stars)
        self.setBackgroundBrush(QColor(40, 40, 80))
        
        # Счет
        self.score = 0
        
        # Таймер для движения врагов и стрельбы
        self.enemy_move_timer = QTimer()
        self.enemy_move_timer.timeout.connect(self.move_enemies)
        self.enemy_move_timer.start(50)
        
        self.enemy_shoot_timer = QTimer()
        self.enemy_shoot_timer.timeout.connect(self.enemy_shoot)
        self.enemy_shoot_timer.start(1500)
        
        # Для стрельбы игрока (Шелли - ближний бой)
        self.player_bullet_range = 150  # ОЧЕНЬ короткая дистанция (ближний бой)
        self.player_bullet_speed = 12    # Скорость пуль
        self.last_shot_time = 0
        self.shot_cooldown = 1000
    
    def load_brawler_image(self, filename):
        """Загружает и масштабирует изображение бравлера"""
        if os.path.exists(filename):
            pixmap = QPixmap(filename)
        else:
            pixmap = QPixmap(60, 60)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            painter.setBrush(QColor(255, 100, 100))
            painter.drawEllipse(0, 0, 60, 60)
            painter.end()
        
        return pixmap.scaled(60, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    
    def spawn_enemy(self):
        """Создает нового врага"""
        enemy = QGraphicsPixmapItem(self.enemy_image)
        x = random.randint(50, 700)
        enemy.setPos(x, -60)
        enemy.health = 50
        self.addItem(enemy)
        self.enemies.append(enemy)
    
    def move_enemies(self):
        """Двигает врагов и их снаряды"""
        # Движение врагов
        for enemy in self.enemies[:]:
            # Двигаться к игроку
            if enemy.x() < self.player.x():
                enemy.setPos(enemy.x() + 1, enemy.y() + 2)
            else:
                enemy.setPos(enemy.x() - 1, enemy.y() + 2)
            
            # Проверка выхода за границы
            if enemy.y() > 600 or enemy.x() < -60 or enemy.x() > 800:
                self.removeItem(enemy)
                self.enemies.remove(enemy)
        
        # Движение снарядов игрока - ПРАВИЛЬНО ВВЕРХ
        for bullet in self.bullets[:]:
            # Двигаем пулю ВВЕРХ (dy отрицательный)
            bullet.setPos(bullet.x() + bullet.dx, bullet.y() + bullet.dy)
            
            # Проверяем короткую дистанцию (ближний бой)
            distance_traveled = ((bullet.x() - bullet.start_x) ** 2 + (bullet.y() - bullet.start_y) ** 2) ** 0.5
            if distance_traveled > self.player_bullet_range or bullet.y() < -10:
                self.removeItem(bullet)
                self.bullets.remove(bullet)
        
        # Движение снарядов врагов
        for bullet in self.enemy_bullets[:]:
            bullet.setPos(bullet.x(), bullet.y() + 6)
            if bullet.y() > 600:
                self.removeItem(bullet)
                self.enemy_bullets.remove(bullet)
    
    def enemy_shoot(self):
        """Враги стреляют в игрока"""
        for enemy in self.enemies:
            if random.random() < 0.3:
                self.create_enemy_bullet(enemy.x() + 30, enemy.y() + 60)
    
    def create_enemy_bullet(self, x, y):
        """Создает снаряд врага"""
        bullet = QGraphicsPixmapItem(self.create_bullet_pixmap(Qt.red))
        bullet.setPos(x, y)
        bullet.damage = 10
        self.addItem(bullet)
        self.enemy_bullets.append(bullet)
    
    def create_bullet_pixmap(self, color):
        """Создает изображение снаряда"""
        pixmap = QPixmap(12, 12)  # Немного больше для видимости
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setBrush(color)
        painter.drawEllipse(0, 0, 12, 12)
        painter.end()
        return pixmap
    
    def player_shoot(self):
        """Стрельба игрока как у Шелли (дробовик) - ТОЛЬКО ВВЕРХ"""
        current_time = QTime.currentTime().msecsSinceStartOfDay()
        
        # Проверяем перезарядку
        if current_time - self.last_shot_time < self.shot_cooldown:
            return
        
        self.last_shot_time = current_time
        
        # Создаем несколько пуль, летящих веером ВВЕРХ
        num_bullets = 5
        spread_angle = 60  # Угол разлета пуль
        
        player_center_x = self.player.x() + 30
        player_center_y = self.player.y() + 30
        
        for i in range(num_bullets):
            # Угол для каждой пули (всегда вверх с небольшим разбросом)
            angle = -90 + (spread_angle / (num_bullets - 1)) * i - spread_angle / 2
            
            # Преобразуем угол в радианы
            angle_rad = math.radians(angle)
            
            # Направление движения - ВВЕРХ (отрицательный Y)
            dx = math.sin(angle_rad) * self.player_bullet_speed
            dy = -math.cos(angle_rad) * self.player_bullet_speed  # ОТРИЦАТЕЛЬНЫЙ - ВВЕРХ
            
            # Создаем пулю
            bullet = QGraphicsPixmapItem(self.create_bullet_pixmap(Qt.yellow))
            bullet.setPos(player_center_x - 6, player_center_y - 6)
            bullet.damage = 15
            bullet.dx = dx
            bullet.dy = dy
            bullet.start_x = player_center_x
            bullet.start_y = player_center_y
            
            self.addItem(bullet)
            self.bullets.append(bullet)
    
    def check_collisions(self):
        """Проверяет столкновения"""
        # Проверка попаданий игрока по врагам
        for bullet in self.bullets[:]:
            for enemy in self.enemies[:]:
                if bullet.collidesWithItem(enemy):
                    enemy.health -= bullet.damage
                    self.removeItem(bullet)
                    self.bullets.remove(bullet)
                    
                    if enemy.health <= 0:
                        self.removeItem(enemy)
                        self.enemies.remove(enemy)
                        self.score += 10
                    break
        
        # Проверка попаданий врагов по игроку
        for bullet in self.enemy_bullets[:]:
            if bullet.collidesWithItem(self.player):
                self.player_health -= bullet.damage
                self.removeItem(bullet)
                self.enemy_bullets.remove(bullet)
                
                if self.player_health <= 0:
                    self.player_health = 0


class GameView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.scene = GameScene()
        self.setScene(self.scene)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFixedSize(800, 600)
        
        # Устанавливаем вид на центр сцены
        self.setSceneRect(0, 0, 800, 600)
        self.centerOn(400, 300)
        
        # Таймер для обновления игры
        self.game_timer = QTimer()
        self.game_timer.timeout.connect(self.update_game)
        self.game_timer.start(30)
        
        # Управление
        self.keys_pressed = {
            Qt.Key_W: False,
            Qt.Key_A: False,
            Qt.Key_S: False,
            Qt.Key_D: False,
            Qt.Key_Up: False,
            Qt.Key_Down: False,
            Qt.Key_Left: False,
            Qt.Key_Right: False,
            Qt.Key_Space: False,
            Qt.Key_Escape: False
        }
        
        # Интерфейс игры
        self.setup_ui()
    
    def setup_ui(self):
        """Настраивает игровой интерфейс"""
        # Панель счета и здоровья
        self.info_widget = QWidget()
        self.info_widget.setStyleSheet("""
            QWidget {
                background: rgba(0, 0, 0, 150);
                border-radius: 10px;
                border: 2px solid #ffcc00;
            }
        """)
        self.info_widget.setFixedSize(200, 80)
        
        info_layout = QVBoxLayout(self.info_widget)
        
        self.score_label = QLabel("Счет: 0")
        self.score_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 16px;
                font-weight: bold;
                background: transparent;
            }
        """)
        
        self.health_label = QLabel("Здоровье: 100/100")
        self.health_label.setStyleSheet("""
            QLabel {
                color: #ff6b6b;
                font-size: 16px;
                font-weight: bold;
                background: transparent;
            }
        """)
        
        info_layout.addWidget(self.score_label)
        info_layout.addWidget(self.health_label)
        
        # Кнопка выхода
        self.exit_button = QPushButton("ВЫЙТИ ИЗ ИГРЫ")
        self.exit_button.setStyleSheet("""
            QPushButton {
                background: #e74c3c;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background: #c0392b;
            }
        """)
        self.exit_button.clicked.connect(self.exit_game)
        self.exit_button.hide()
        
        # Добавляем элементы на сцену
        self.score_proxy = self.scene.addWidget(self.info_widget)
        self.score_proxy.setPos(10, 10)
        
        self.exit_proxy = self.scene.addWidget(self.exit_button)
        self.exit_proxy.setPos(650, 10)
        
        # Подсказка управления
        self.controls_label = QLabel("Управление: WASD или Стрелки\nСтрельба: Пробел\nШелли - ближний бой!")
        self.controls_label.setStyleSheet("""
            QLabel {
                color: #00ff00;
                font-size: 14px;
                font-weight: bold;
                background: rgba(0, 0, 0, 150);
                padding: 10px;
                border-radius: 5px;
            }
        """)
        self.controls_label.setAlignment(Qt.AlignCenter)
        self.controls_proxy = self.scene.addWidget(self.controls_label)
        self.controls_proxy.setPos(280, 10)
    
    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        
        if key in self.keys_pressed:
            self.keys_pressed[key] = True
            
        if key == Qt.Key_Escape:
            self.toggle_exit_button()
    
    def keyReleaseEvent(self, event: QKeyEvent):
        key = event.key()
        
        if key in self.keys_pressed:
            self.keys_pressed[key] = False
            
        if key == Qt.Key_Space:
            self.scene.player_shoot()
    
    def update_game(self):
        # Движение игрока
        speed = 5
        
        if (self.keys_pressed[Qt.Key_W] or self.keys_pressed[Qt.Key_Up]) and self.scene.player.y() > 0:
            self.scene.player.setPos(self.scene.player.x(), self.scene.player.y() - speed)
        
        if (self.keys_pressed[Qt.Key_S] or self.keys_pressed[Qt.Key_Down]) and self.scene.player.y() < 540:
            self.scene.player.setPos(self.scene.player.x(), self.scene.player.y() + speed)
        
        if (self.keys_pressed[Qt.Key_A] or self.keys_pressed[Qt.Key_Left]) and self.scene.player.x() > 0:
            self.scene.player.setPos(self.scene.player.x() - speed, self.scene.player.y())
        
        if (self.keys_pressed[Qt.Key_D] or self.keys_pressed[Qt.Key_Right]) and self.scene.player.x() < 740:
            self.scene.player.setPos(self.scene.player.x() + speed, self.scene.player.y())
        
        # Обновление игры
        self.scene.check_collisions()
        
        # Обновление интерфейса
        self.score_label.setText(f"Счет: {self.scene.score}")
        
        health_color = "#2ecc71" if self.scene.player_health > 50 else "#f39c12" if self.scene.player_health > 25 else "#e74c3c"
        self.health_label.setText(f"Здоровье: {self.scene.player_health}/{self.scene.max_health}")
        self.health_label.setStyleSheet(f"""
            QLabel {{
                color: {health_color};
                font-size: 16px;
                font-weight: bold;
                background: transparent;
            }}
        """)
        
        if self.scene.player_health <= 0:
            self.game_over()
    
    def toggle_exit_button(self):
        if self.exit_button.isVisible():
            self.exit_button.hide()
        else:
            self.exit_button.show()
    
    def game_over(self):
        """Конец игры"""
        self.game_timer.stop()
        self.scene.enemy_timer.stop()
        self.scene.enemy_move_timer.stop()
        self.scene.enemy_shoot_timer.stop()
        
        game_over_text = QLabel("ИГРА ОКОНЧЕНА!\nВаш счет: " + str(self.scene.score))
        game_over_text.setStyleSheet("""
            QLabel {
                color: #e74c3c;
                font-size: 32px;
                font-weight: bold;
                background: rgba(0, 0, 0, 200);
                padding: 30px;
                border-radius: 15px;
                border: 3px solid #e74c3c;
            }
        """)
        game_over_text.setAlignment(Qt.AlignCenter)
        
        game_over_widget = QWidget()
        game_over_widget.setFixedSize(400, 200)
        layout = QVBoxLayout(game_over_widget)
        layout.addWidget(game_over_text)
        
        game_over_proxy = self.scene.addWidget(game_over_widget)
        game_over_proxy.setPos(200, 200)
    
    def exit_game(self):
        self.parent.show_normal_mode()

class BrawlStarsHandbook(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Brawl Stars - Официальный справочник")
        self.setGeometry(100, 100, 1200, 800)
        
        # Установка стиля приложения
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #1a1a2e, stop: 1 #16213e);
            }
            QFrame {
                background-color: rgba(255, 255, 255, 15);
                border-radius: 10px;
                border: 2px solid rgba(255, 204, 0, 100);
            }
            QLabel {
                color: #ffffff;
                padding: 5px;
            }
            QLabel#Title {
                color: #ffcc00;
                font-size: 24px;
                font-weight: bold;
            }
            QLabel#Description {
                color: #e6e6e6;
                font-size: 16px;
                background: rgba(0, 0, 0, 100);
                border-radius: 10px;
                padding: 15px;
            }
            QPushButton {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #ff6b6b, stop: 1 #ee5a24);
                color: white;
                border: none;
                padding: 12px;
                border-radius: 8px;
                font-weight: bold;
                font-size: 16px;
                min-width: 120px;
            }
            QPushButton:hover {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #ff8888, stop: 1 #ff6b6b);
            }
            QPushButton:pressed {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #ee5a24, stop: 1 #ff6b6b);
            }
            QPushButton#MenuButton {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                stop: 0 #3498db, stop: 1 #2980b9);
                font-size: 18px;
                padding: 15px;
            }
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)
        
        self.initUI()
        
    def initUI(self):
        # Центральный виджет
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setSpacing(10)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Заголовок приложения
        title_label = QLabel("BRAWL STARS - СПРАВОЧНИК")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setObjectName("Title")
        title_label.setStyleSheet("""
            QLabel {
                color: #ffcc00;
                font-size: 32px;
                font-weight: bold;
                padding: 20px;
                background: rgba(0, 0, 0, 120);
                border-radius: 15px;
                border: 3px solid #ffcc00;
            }
        """)
        
        # Добавляем эффект тени к заголовку
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(255, 204, 0, 150))
        shadow.setOffset(0, 0)
        title_label.setGraphicsEffect(shadow)
        
        self.main_layout.addWidget(title_label)
        
        # Кнопка меню
        self.menu_button = QPushButton("☰ МЕНЮ")
        self.menu_button.setObjectName("MenuButton")
        self.menu_button.setFixedHeight(50)
        self.menu_button.clicked.connect(self.toggle_menu)
        self.main_layout.addWidget(self.menu_button)
        
        # Выдвижное меню
        self.menu_frame = QFrame()
        self.menu_frame.setFixedHeight(0)
        self.menu_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(26, 26, 46, 240);
                border-bottom-left-radius: 15px;
                border-bottom-right-radius: 15px;
                border: 2px solid #3498db;
            }
        """)
        
        menu_layout = QHBoxLayout(self.menu_frame)
        menu_layout.setSpacing(15)
        menu_layout.setContentsMargins(20, 15, 20, 15)
        
        # Кнопки меню
        buttons = [
            ("🏠 ОСНОВНОЕ", self.show_main),
            ("🎯 БРАВЛЕРЫ", self.show_brawlers),
            ("🎴 КАРТЫ", self.show_cards),
            ("💰 ВАЛЮТА", self.show_currency),
            ("🕹️ ПРОТОТИП", self.show_prototype)
        ]
        
        for text, slot in buttons:
            btn = QPushButton(text)
            btn.setFixedHeight(45)
            btn.clicked.connect(slot)
            menu_layout.addWidget(btn)
        
        self.main_layout.addWidget(self.menu_frame)
        
        # Область контента
        self.content_area = QScrollArea()
        self.content_area.setWidgetResizable(True)
        self.content_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollArea > QWidget > QWidget {
                background: transparent;
            }
        """)
        
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setAlignment(Qt.AlignTop)
        self.content_layout.setSpacing(20)
        self.content_layout.setContentsMargins(10, 10, 10, 10)
        self.content_area.setWidget(self.content_widget)
        
        self.main_layout.addWidget(self.content_area)
        
        # Анимация меню
        self.menu_animation = QPropertyAnimation(self.menu_frame, b"maximumHeight")
        self.menu_animation.setDuration(400)
        self.menu_animation.setEasingCurve(QEasingCurve.OutCubic)
        
        self.menu_open = False
        self.show_main()  # Показываем основной контент по умолчанию
        
        # Игровой режим
        self.game_widget = None
        
    def toggle_menu(self):
        if self.menu_open:
            self.menu_animation.setStartValue(100)
            self.menu_animation.setEndValue(0)
        else:
            self.menu_animation.setStartValue(0)
            self.menu_animation.setEndValue(100)
        
        self.menu_animation.start()
        self.menu_open = not self.menu_open
        
    def clear_content(self):
        for i in reversed(range(self.content_layout.count())):
            widget = self.content_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
                
    def create_section(self, title, description, image_path=None):
        section_frame = QFrame()
        section_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 0, 0, 120);
                border-radius: 15px;
                border: 2px solid #ffcc00;
                padding: 10px;
            }
        """)
        
        layout = QVBoxLayout(section_frame)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignCenter)
        
        # Заголовок
        title_label = QLabel(title)
        title_label.setObjectName("Title")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Контейнер для изображения и описания
        content_frame = QFrame()
        content_frame.setStyleSheet("QFrame { background: transparent; border: none; }")
        content_layout = QVBoxLayout(content_frame)
        content_layout.setAlignment(Qt.AlignCenter)
        
        # Изображение (если есть)
        if image_path:
            image_container = QFrame()
            image_container.setStyleSheet("""
                QFrame {
                    background: rgba(0, 0, 0, 150);
                    border-radius: 10px;
                    border: 2px solid #3498db;
                }
            """)
            image_layout = QVBoxLayout(image_container)
            image_layout.setAlignment(Qt.AlignCenter)
            
            image_label = QLabel()
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(300, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                image_label.setPixmap(pixmap)
                image_label.setAlignment(Qt.AlignCenter)
                image_label.setStyleSheet("padding: 10px;")
                image_layout.addWidget(image_label)
            
            content_layout.addWidget(image_container)
        
        # Описание
        desc_container = QFrame()
        desc_container.setStyleSheet("""
            QFrame {
                background: transparent;
                border: none;
            }
        """)
        desc_layout = QVBoxLayout(desc_container)
        desc_layout.setAlignment(Qt.AlignCenter)
        
        desc_label = QLabel(description)
        desc_label.setObjectName("Description")
        desc_label.setWordWrap(True)
        desc_label.setAlignment(Qt.AlignCenter)
        desc_layout.addWidget(desc_label)
        
        content_layout.addWidget(desc_container)
        layout.addWidget(content_frame)
        
        return section_frame
    
    def show_main(self):
        self.clear_content()
        self.setWindowTitle("Brawl Stars - Основная информация")
        
        # Создаем красивый контент для основной страницы
        main_content = """
        <h1 style="color: #ffcc00; text-align: center;">ДОБРО ПОЖАЛОВАТЬ В BRAWL STARS! 🎮</h1>
        
        <p style="font-size: 18px; text-align: center;"><b>Brawl Stars</b> - это динамичная мобильная игра от создателей Clash of Clans и Clash Royale!<br>
        Присоединяйся к миллионам игроков по всему миру в эпических сражениях 3 на 3!</p>
        
        <h2 style="color: #ff6b6b; text-align: center;">🔥 Почему стоит играть в Brawl Stars?</h2>
        <div style="text-align: center;">
            <p>• <b>200+ миллионов</b> активных игроков по всему миру</p>
            <p>• <b>50+ уникальных бравлеров</b> с особыми способностями</p>
            <p>• <b>15+ различных режимов игры</b> на любой вкус</p>
            <p>• Регулярные обновления и новые события</p>
            <p>• Яркая графика и захватывающий геймплей</p>
        </div>
        
        <h2 style="color: #3498db; text-align: center;">🏆 Стань легендой!</h2>
        <p style="text-align: center;">Собирай коллекцию бравлеров, улучшай их способности и доминируй на арене!<br>
        Участвуй в турнирах, создавай клубы с друзьями и достигай вершины рейтинга!</p>
        
        <div style="text-align: center; background: rgba(255, 204, 0, 30); border-radius: 15px; padding: 20px; border: 2px solid #ffcc00;">
            <h2 style="color: #ffcc00;">🚀 Начни играть прямо сейчас!</h2>
            <p style="font-size: 18px;">Скачай игру бесплатно и получи бонусы для новичков!</p>
            <p style="font-size: 20px; color: #ffcc00;"><b>Доступно на iOS и Android</b></p>
        </div>
        """
        
        content_label = QLabel(main_content)
        content_label.setStyleSheet("""
            QLabel {
                background-color: rgba(0, 0, 0, 100);
                border-radius: 15px;
                padding: 30px;
                color: #e6e6e6;
                font-size: 16px;
                border: 2px solid #ff6b6b;
            }
        """)
        content_label.setWordWrap(True)
        content_label.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(content_label)
        
    def show_brawlers(self):
        self.clear_content()
        self.setWindowTitle("Brawl Stars - Бравлеры")
        
        # Заголовок раздела
        title = QLabel("КОЛЛЕКЦИЯ БРАВЛЕРОВ")
        title.setStyleSheet("""
            QLabel {
                color: #ffcc00;
                font-size: 28px;
                font-weight: bold;
                background: rgba(0, 0, 0, 150);
                border-radius: 15px;
                padding: 20px;
                border: 3px solid #ff6b6b;
                text-align: center;
            }
        """)
        title.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(title)
        
        # Здесь вы можете добавить реальные пути к изображениям
        brawlers = [
            ("ШЕЛЛИ", "Универсальный боец с дробовиком. Отлично подходит для новичков! Её суперспособность позволяет нанести огромный урон и отбросить противников.", "brawler1.jpg"),
            ("КОЛТ", "Быстрый стрелок с шестизарядным револьвером. Идеален для точных выстрелов! Его суперспособность - быстрая очередь из 6 выстрелов.", "brawler2.jpg"),
            ("БULL", "Танк с мощным дробовиком. Отлично подходит для ближнего боя! Может прорываться сквозь препятствия с помощью своей суперспособности.", "brawler3.jpg")
        ]
        
        for title_text, desc, img in brawlers:
            section = self.create_section(title_text, desc, img)
            self.content_layout.addWidget(section)
            
    def show_cards(self):
        self.clear_content()
        self.setWindowTitle("Brawl Stars - Карты")
        
        # Заголовок раздела
        title = QLabel("СИСТЕМА КАРТ И УЛУЧШЕНИЙ")
        title.setStyleSheet("""
            QLabel {
                color: #ffcc00;
                font-size: 28px;
                font-weight: bold;
                background: rgba(0, 0, 0, 150);
                border-radius: 15px;
                padding: 20px;
                border: 3px solid #3498db;
                text-align: center;
            }
        """)
        title.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(title)
        
        cards = [
            ("КАРТА УМЕНИЙ", "Карта умений в Brawl Stars - это специальная карта, которая открывает уникальную способность для бравлера. Она значительно усиливает героя и меняет стиль игры.", "card1.png"),
            ("КАРТА МИРАЖЕЙ", "Карта Миражей - пустынная арена с обманчивой планировкой, где дальнобойные бравлеры доминируют благодаря открытому центру и тактическим кустам для засад. Идеальна для точных выстрелов и стратегических маневров.", "card2.jpg"),
            ("КАРТА ГРОХОТ В ДЖУНГЛЯХ", "Карта Грохот в джунглях - это плотная тропическая арена с множеством кустов и узких проходов, где ближние бои и внезапные столкновения решают всё. Идеальна для танков и бравлеров ближнего боя.", "card3.png")
        ]
        
        for title_text, desc, img in cards:
            section = self.create_section(title_text, desc, img)
            self.content_layout.addWidget(section)
            
    def show_currency(self):
        self.clear_content()
        self.setWindowTitle("Brawl Stars - Валюта")
        
        # Заголовок раздела
        title = QLabel("ИГРОВАЯ ВАЛЮТА И РЕСУРСЫ")
        title.setStyleSheet("""
            QLabel {
                color: #ffcc00;
                font-size: 28px;
                font-weight: bold;
                background: rgba(0, 0, 0, 150);
                border-radius: 15px;
                padding: 20px;
                border: 3px solid #27ae60;
                text-align: center;
            }
        """)
        title.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(title)
        
        currencies = [
            ("МОНЕТЫ", "Основная валюта для улучшения бравлеров и их способностей! Золото можно получить в боях, из ящиков и в качестве наград.", "gold.jpg"),
            ("ГЕМЫ", "Премиальная валюта для покупки боевых пропусков и специальных предложений! Самоцветы можно приобрести за реальные деньги или получить в наградах.", "gems.png"),
            ("ЖЕТОНЫ", "Необходимы для получения карт усиления для бравлеров! Можно получить из ящиков и в качестве наград за повышение уровня.", "power.png")
        ]
        
        for title_text, desc, img in currencies:
            section = self.create_section(title_text, desc, img)
            self.content_layout.addWidget(section)
            
    def show_prototype(self):
        self.clear_content()
        self.setWindowTitle("Brawl Stars - Прототип")
        
        # Заголовок раздела
        title = QLabel("ПРОТОТИП ИГРЫ BRAWL STARS")
        title.setStyleSheet("""
            QLabel {
                color: #ffcc00;
                font-size: 28px;
                font-weight: bold;
                background: rgba(0, 0, 0, 150);
                border-radius: 15px;
                padding: 20px;
                border: 3px solid #9b59b6;
                text-align: center;
            }
        """)
        title.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(title)
        
        # Кнопка для запуска игры
        game_button = QPushButton("🚀 ЗАПУСТИТЬ ПРОТОТИП ИГРЫ")
        game_button.setObjectName("MenuButton")
        game_button.setFixedHeight(60)
        game_button.clicked.connect(self.start_game)
        self.content_layout.addWidget(game_button)
        
        # Инструкции
        instructions = QLabel("""
        <div style="text-align: center; background: rgba(155, 89, 182, 30); border-radius: 15px; padding: 20px; border: 2px solid #9b59b6;">
            <h3 style="color: #9b59b6;">🎮 Управление в игре:</h3>
            <p><b>W, A, S, D</b> - движение персонажа</p>
            <p><b>ПРОБЕЛ</b> - стрельба</p>
            <p><b>ESC</b> - показать/скрыть кнопку выхода</p>
        </div>
        """)
        instructions.setStyleSheet("""
            QLabel {
                background-color: rgba(0, 0, 0, 100);
                border-radius: 15px;
                padding: 20px;
                color: #e6e6e6;
                font-size: 16px;
            }
        """)
        instructions.setWordWrap(True)
        instructions.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(instructions)
    
    def start_game(self):
        # Скрываем основной интерфейс
        self.content_area.hide()
        self.menu_button.hide()
        
        # Создаем игровой виджет
        self.game_widget = QWidget()
        game_layout = QVBoxLayout(self.game_widget)
        game_layout.setContentsMargins(0, 0, 0, 0)
        game_layout.setSpacing(0)
        
        # Создаем игровое поле
        self.game_view = GameView(self)
        game_layout.addWidget(self.game_view)
        
        # Устанавливаем игровой виджет
        self.main_layout.addWidget(self.game_widget)
        
        # Устанавливаем фокус на игровое поле
        self.game_view.setFocus()
        
        # Переходим в полноэкранный режим
        self.showFullScreen()
    
    def show_normal_mode(self):
        # Возвращаем обычный режим
        self.showNormal()
        
        # Удаляем игровой виджет
        if self.game_widget:
            self.main_layout.removeWidget(self.game_widget)
            self.game_widget.deleteLater()
            self.game_widget = None
        
        # Показываем основной интерфейс
        self.content_area.show()
        self.menu_button.show()
        
        # Возвращаемся к разделу прототипа
        self.show_prototype()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Установка шрифта
    font = QFont("Arial", 12)
    app.setFont(font)
    
    window = BrawlStarsHandbook()
    window.show()
    sys.exit(app.exec())