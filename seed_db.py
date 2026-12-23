import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from projects.models import ProjectCategory, Project
from gallery.models import ArtworkCategory, Artwork
from articles.models import Article, Exhibition
from leads.models import Lead
from datetime import date

User = get_user_model()

# 1. Superuser (created strictly from explicit environment credentials)
admin_username = os.environ.get('ADMIN_USERNAME', '').strip()
admin_password = os.environ.get('ADMIN_PASSWORD', '').strip()
admin_email = os.environ.get('ADMIN_EMAIL', 'admin@equipage-studio.ru').strip()
if admin_username and admin_password:
    if not User.objects.filter(username=admin_username).exists():
        User.objects.create_superuser(admin_username, admin_email, admin_password)
        print(f"Superuser created from environment: {admin_username}")
    else:
        print("Superuser already exists")
else:
    print("ADMIN_USERNAME / ADMIN_PASSWORD not set: skipping automatic superuser creation")

# 2. Project Categories (Синхронизировано по требованию Натальи и Александра)
cat_bars, _ = ProjectCategory.objects.get_or_create(slug='bars-restaurants', defaults={'name': 'Бары, рестораны и офисы', 'order': 1})
cat_bars.name = 'Бары, рестораны и офисы'
cat_bars.save()
cat_hotels, _ = ProjectCategory.objects.get_or_create(name='Отели', slug='hotels', defaults={'order': 2})
cat_residences, _ = ProjectCategory.objects.get_or_create(name='Частные резиденции', slug='residences', defaults={'order': 3})

# 3. Projects (Флагманы: Coyote Ugly, Горыныч, Отели, Резиденции)
projects_data = [
    {
        'title': 'Культовые бары Coyote Ugly (серия из 4 заведений)',
        'slug': 'coyote-ugly-bars',
        'category': cat_bars,
        'client_name': 'Coyote Ugly Saloon Russia',
        'location': 'Москва / Санкт-Петербург / Казань / Сочи',
        'area_sqm': 1200,
        'year': 2024,
        'duration': '4 месяца',
        'short_description': 'Комплексная отделка флагманских баров сети: авторские рельефные стены с брутальной фактурой, состаренный массив дуба, монолитная барная стойка с медной обшивкой и художественная графика.',
        'scope_of_work': 'Комплексный fit-out под ключ; Авторские фактурные штукатурки и состаренные поверхности; Монолитная барная стойка из меди и дуба; Звукоизоляция и износостойкие покрытия пола; Монтаж авторского освещения',
        'image_url': '/static/images/case_bar_coyote.jpg',
        'is_featured': True,
        'order': 1
    },
    {
        'title': 'Ресторан «Горыныч» — монументальная роспись и отделка',
        'slug': 'gorynych-restaurant',
        'category': cat_bars,
        'client_name': 'White Rabbit Family',
        'location': 'Москва, Рождественский бульвар',
        'area_sqm': 680,
        'year': 2024,
        'duration': '2 месяца',
        'short_description': 'Монументальное художественное панно во всю высоту зала, минеральные штукатурки с эффектом древней патины, золочение и состаренное дерево.',
        'scope_of_work': 'Авторская настенная роспись и монументальное панно; Декоративные известковые фактуры с минеральными пигментами; Тонирование и патинирование балок; Финишная гидрофобная защита поверхностей',
        'image_url': '/static/images/case_gorynych.jpg',
        'is_featured': True,
        'order': 2
    },
    {
        'title': 'Отель The Oro — реновация лобби и представительских зон',
        'slug': 'hotel-the-oro-lobby',
        'category': cat_hotels,
        'client_name': 'The Oro Hospitality Group',
        'location': 'Москва, Центр',
        'area_sqm': 1850,
        'year': 2025,
        'duration': '3.5 месяца',
        'short_description': 'Комплексный fit-out входной группы, лобби-бара и лаунж-зон. Создание монументальной скульптурной волны из авторской известковой штукатурки с криволинейной подсветкой.',
        'scope_of_work': 'Инженерный демонтаж и усиление конструкций; Скульптурные рельефные стены ручной работы; Бесшовные полы терраццо с латунной расшивкой; Изготовление стойки ресепшн из цельного мрамора Calacatta; Комплексный светодизайн',
        'image_url': '/static/images/case_hotel.jpg',
        'is_featured': True,
        'order': 3
    },
    {
        'title': 'Отель «Метрополь Арт» — сьюты и представительские холлы',
        'slug': 'hotel-metropol-art',
        'category': cat_hotels,
        'client_name': 'Metropol Hotel Collection',
        'location': 'Москва, Театральный проезд',
        'area_sqm': 950,
        'year': 2024,
        'duration': '3 месяца',
        'short_description': 'Премиальная отделка сьютов: венецианская штукатурка с зеркальным блеском, реставрация и золочение лепного декора, авторские фрески.',
        'scope_of_work': 'Классическая венецианская штукатурка в 7 слоев; Золочение лепных карнизов сусальным золотом 24K; Авторская роспись потолочных плафонов; Монтаж скрытого кондиционирования',
        'image_url': '/static/images/case_office.jpg',
        'is_featured': True,
        'order': 4
    },
    {
        'title': 'Вилла в Серебряном Бору — комплексная отделка резиденции',
        'slug': 'residence-serebryany-bor',
        'category': cat_residences,
        'client_name': 'Частный владелец',
        'location': 'Москва, Серебряный Бор',
        'area_sqm': 650,
        'year': 2024,
        'duration': '2.5 месяца',
        'short_description': 'Комплексная отделка стен натуральным минеральным травертином, кастомные обеденные столы из микроцемента, коллекционная живопись в интерьере.',
        'scope_of_work': 'Бесшовные покрытия стен фактурным микроцементом; Авторские декоративные панно с барельефом; Изготовление дизайнерских столов из массива дуба и латуни; Художественная интеграция картин',
        'image_url': '/static/images/art_furniture.jpg',
        'is_featured': True,
        'order': 5
    },
    {
        'title': 'Пентхаус на Патриарших прудах — авторские фактуры и роспись',
        'slug': 'residence-patriarshie',
        'category': cat_residences,
        'client_name': 'Частный владелец',
        'location': 'Москва, Патриаршие пруды',
        'area_sqm': 420,
        'year': 2025,
        'duration': '2 месяца',
        'short_description': 'Минималистичные матовые фактуры стен с шелковистым тактильным эффектом, латунные порталы, роспись кабинета графикой.',
        'scope_of_work': 'Бесшовное нанесение матового известкового покрытия; Декорирование латунных порталов; Авторская графика на стенах кабинета; Защитные финишные воски',
        'image_url': '/static/images/hero.jpg',
        'is_featured': True,
        'order': 6
    },
]

for p_data in projects_data:
    Project.objects.update_or_create(slug=p_data['slug'], defaults=p_data)
print("Projects seeded cleanly for 3 categories")

# 4. Artwork Categories (Синхронизировано по требованию Натальи: Живопись и графика, Керамика, Арт-объекты)
cat_paintings, _ = ArtworkCategory.objects.update_or_create(slug='paintings-graphics', defaults={'name': 'Живопись и графика', 'order': 1})
cat_ceramics, _ = ArtworkCategory.objects.update_or_create(slug='ceramics', defaults={'name': 'Керамика', 'order': 2})
cat_art_objects, _ = ArtworkCategory.objects.update_or_create(slug='art-objects', defaults={'name': 'Арт-объекты', 'order': 3})

# 5. Artworks (Чистая презентация)
artworks_data = [
    {
        'title': 'Композиция №14: Терра',
        'slug': 'composition-14-terra',
        'category': cat_paintings,
        'year': 2024,
        'dimensions': '165 × 140 см',
        'medium': 'Холст, масло, фактурная паста, мастихин',
        'status': 'available',
        'price': '380 000 ₽',
        'curator_note': 'Крупноформатная станковая работа с плотной рельефной поверхностью. Многослойное нанесение охристых, песочных и графитовых оттенков создает глубокую осязаемую фактуру.',
        'image_url': '/static/images/art_canvas.jpg',
        'is_featured': True,
        'order': 1
    },
    {
        'title': 'Графический лист №08: Линейный ритм',
        'slug': 'graphic-sheet-08',
        'category': cat_paintings,
        'year': 2024,
        'dimensions': '70 × 50 см (дубовый багет, музейное стекло)',
        'medium': 'Хлопковая бумага ручного отлива, тушь, графит',
        'status': 'available',
        'price': '85 000 ₽',
        'curator_note': 'Камерная графическая серия на фактурной бумаге с необрезным краем. Четкие линейные ритмы и тональные заливки тушью.',
        'image_url': '/static/images/art_graphics.jpg',
        'is_featured': True,
        'order': 2
    },
    {
        'title': 'Ваза «Фактура земли»',
        'slug': 'vase-texture-of-earth',
        'category': cat_ceramics,
        'year': 2025,
        'dimensions': 'h: 46 см, d: 34 см',
        'medium': 'Шамотная глина, ручная лепка, кракле-глазурь, обжиг 1250°C',
        'status': 'available',
        'price': '195 000 ₽',
        'curator_note': 'Авторский скульптурный объект из крупнозернистого шамота. Естественные микротрещины и минеральный цвет глины подчеркивают первозданную красоту материала.',
        'image_url': '/static/images/art_ceramic.jpg',
        'is_featured': True,
        'order': 3
    },
    {
        'title': 'Скульптурная чаша «Ореол»',
        'slug': 'bowl-oreol',
        'category': cat_ceramics,
        'year': 2025,
        'dimensions': 'd: 38 см, h: 18 см',
        'medium': 'Красная глина, ангоб, матовая минеральная глазурь',
        'status': 'available',
        'price': '145 000 ₽',
        'curator_note': 'Интерьерная керамическая чаша с шероховатой минеральной фактурой и глубоким терракотовым оттенком.',
        'image_url': '/static/images/fresco_texture.jpg',
        'is_featured': True,
        'order': 4
    },
    {
        'title': 'Монолитный арт-столик «Скала»',
        'slug': 'monolith-table-skala',
        'category': cat_art_objects,
        'year': 2024,
        'dimensions': '55 × 45 × 48 см',
        'medium': 'Микроцемент, композит, восковое покрытие',
        'status': 'available',
        'price': '220 000 ₽',
        'curator_note': 'Интерьерный монолитный арт-объект с естественной скальной текстурой и бархатистым тактильным финишем.',
        'image_url': '/static/images/art_furniture.jpg',
        'is_featured': True,
        'order': 5
    },
    {
        'title': 'Стеновое арт-панно «Рельеф времени»',
        'slug': 'wall-panel-relief-of-time',
        'category': cat_art_objects,
        'year': 2024,
        'dimensions': '120 × 90 см',
        'medium': 'Минеральный гипс, сусальное золото, патина',
        'status': 'available',
        'price': '270 000 ₽',
        'curator_note': 'Объемное настенное панно с глубоким архитектурным рельефом и благородными акцентами золочения.',
        'image_url': '/static/images/mat_basrelief.jpg',
        'is_featured': True,
        'order': 6
    },
]

# Clean up legacy neuroslop records
Artwork.objects.filter(slug__in=['palimpsest-street-layer-7', 'tectonic-rupture-ceramic', 'architectural-matrix-4']).delete()

for art in artworks_data:
    Artwork.objects.update_or_create(
        slug=art['slug'],
        defaults=art
    )
print("Artworks seeded cleanly")

# 6. Exhibitions
exhibitions_data = [
    {
        'title': 'Материал и форма',
        'venue': 'Центр современного искусства «Винзавод»',
        'city': 'Москва',
        'year': 2025,
        'dates': 'Май — июнь 2025',
        'exhibition_type': 'Персональная выставка',
        'status': 'upcoming',
        'description': 'Масштабный проект, объединяющий станковую живопись, монументальные фрагменты интерьерных фактур и скульптурную керамику мастера.',
        'order': 1
    },
    {
        'title': 'Современные фактуры',
        'venue': 'Галерея «Триумф»',
        'city': 'Москва',
        'year': 2024,
        'dates': 'Октябрь 2024',
        'exhibition_type': 'Групповая выставка',
        'status': 'past',
        'description': 'Экспозиция работ, исследующих тактильность и трансформацию урбанистических материалов в выставочном контексте.',
        'order': 2
    },
    {
        'title': 'Уличная волна: От эскиза к монументу',
        'venue': 'Севкабель Порт',
        'city': 'Санкт-Петербург',
        'year': 2023,
        'dates': 'Июль 2023',
        'exhibition_type': 'Кураторский проект',
        'status': 'past',
        'description': 'Исторический срез пионеров российского уличного искусства и их эволюции в станковое и монументальное искусство.',
        'order': 3
    }
]

# Clean up legacy neuroslop exhibitions
Exhibition.objects.filter(title__icontains='Археология').delete()
Exhibition.objects.filter(title__icontains='Теория Стен').delete()

for exh in exhibitions_data:
    Exhibition.objects.update_or_create(
        title=exh['title'],
        defaults=exh
    )
print("Exhibitions seeded cleanly")

# 7. Articles
if not Article.objects.exists():
    Article.objects.create(
        title='Почему отели 5* и флагманские офисы выбирают авторские фактуры вместо стандартных панелей',
        slug='author-surfaces-for-luxury-hotels',
        tag='Fit-Out Экспертиза',
        summary='Разбираем экономику и эстетику монументальных покрытий: как бесшовные авторские стены сокращают затраты на эксплуатацию и повышают капитализацию коммерческого объекта.',
        content='<p>В сегменте коммерческой недвижимости представительского класса типовые отделочные материалы быстро устаревают морально и физически. Авторские минеральные покрытия на основе микроцемента, извести и кварца обладают антивандальной стойкостью до 15 лет и не требуют стыковочных швов...</p>',
        image_url='/static/images/case_hotel.jpg',
        read_time='5 мин',
        published_date=date(2025, 1, 15),
        is_published=True
    )
    Article.objects.create(
        title='Генезис формы: 25 лет от баллона с краской до монументальных интерьерных объемов',
        slug='genesis-from-spraycan-to-architectural-volumes',
        tag='Манифест мастера',
        summary='Александр Попыкин рассказывает об уроках уличной волны 1998 года, работе с пропорциями архитектурных объемов и создании уникальных фактурных формул.',
        content='<p>Уличное искусство учит мгновенно чувствовать масштаб. Стена высотой в 6 метров не прощает ошибок в композиции. Этот опыт мы перенесли в 2011 году в интерьеры крупных объектов...</p>',
        image_url='/static/images/hero.jpg',
        read_time='6 мин',
        published_date=date(2024, 11, 20),
        is_published=True
    )
    print("Articles seeded")

# 8. Sample Leads in CRM
if not Lead.objects.exists():
    Lead.objects.create(
        name='Константин Романов',
        company='Девелопмент Групп «Северный Квартал»',
        phone='+7 (916) 450-22-11',
        email='romanov@nordquarter.ru',
        object_type='Девелопмент / Лобби и МОП ЖК',
        area_range='1500–5000 м²',
        service_needed='Комплексный fit-out под ключ + авторские фактурные стены входных групп',
        timeline='В течение 1-3 месяцев',
        estimated_cost='от 25 000 000 ₽',
        message='Необходима комплексная отделка 3 входных лобби в жилом комплексе премиум-класса. Ищем подрядчика со своим производством и художественным надзором.',
        source='quiz',
        status='audit_booked',
        manager_notes='Наталья: Выезд главного инженера на объект согласован на вторник 11:00. Взять планшетный бокс с образцами фактур для архитектора проекта.'
    )
    Lead.objects.create(
        name='Елена Савельева',
        company='Архитектурное бюро «Форма и Пространство»',
        phone='+7 (925) 880-99-33',
        email='elena@form-arch.com',
        object_type='Бутик-отель / Ресторан',
        area_range='500–1500 м²',
        service_needed='Заказ Sample Box с выкрасами фактур под проект отеля в Сочи',
        timeline='Стадия проектирования / Тендер',
        estimated_cost='12 000 000 ₽',
        source='sample_box',
        status='kp_sent',
        manager_notes='Наталья: Sample Box отправлен СДЭКом. Каталог и прайс-лист высланы на почту.'
    )
    print("Leads seeded")

# 9. Materials & Calculator Seed
from materials.models import MaterialCategory, DecorativeMaterial

cat_plaster, _ = MaterialCategory.objects.update_or_create(slug='plasters', defaults={'name': 'Минеральные штукатурки', 'order': 1})
cat_micro, _ = MaterialCategory.objects.update_or_create(slug='microcement', defaults={'name': 'Бесшовный микроцемент', 'order': 2})
cat_mural, _ = MaterialCategory.objects.update_or_create(slug='murals', defaults={'name': 'Монументальная роспись', 'order': 3})
cat_gold, _ = MaterialCategory.objects.update_or_create(slug='gilding', defaults={'name': 'Золочение', 'order': 4})
cat_relief, _ = MaterialCategory.objects.update_or_create(slug='reliefs', defaults={'name': 'Скульптурные барельефы', 'order': 5})
cat_venice, _ = MaterialCategory.objects.update_or_create(slug='venetian', defaults={'name': 'Венецианская штукатурка', 'order': 6})

materials_data = [
    {
        'slug': 'plaster',
        'name': 'Минеральная фактурная штукатурка',
        'category': cat_plaster,
        'badge': 'Популярный выбор',
        'price_per_sqm': 4200,
        'material_cost_ratio': 0.35,
        'speed_sqm_per_day': 25,
        'short_desc': 'Травертин, марморино, скальный срез, архитектурный бетон. Моющаяся, дышащая основа.',
        'full_desc': 'Экологичное известковое покрытие на основе выдержанной гашеной извести и мраморной муки тонкого помола. Создает благородную тактильную поверхность с эффектом натурального камня травертина или марморино. Материал абсолютно паропроницаем, не накапливает статическое электричество и со временем набирает прочность за счет естественной карбонизации извести.',
        'composition': 'Выдержанная гидравлическая известь, мраморная мука, минеральные пигменты',
        'application_areas': 'Гостиные, холлы, спальни, рестораны, представительские офисы',
        'image_url': '/static/images/mat_mineral_plaster.jpg',
        'order': 1,
    },
    {
        'slug': 'microcement',
        'name': 'Архитектурный микроцемент',
        'category': cat_micro,
        'badge': 'Влагостойкий',
        'price_per_sqm': 4800,
        'material_cost_ratio': 0.38,
        'speed_sqm_per_day': 20,
        'short_desc': 'Бесшовный монолит для санузлов, ванных комнат, полов и монолитных плоскостей без стыков.',
        'full_desc': 'Высокотехнологичный полимерно-минеральный состав толщиной 2-3 мм, образующий сверхпрочную бесшовную мембрану. Идеален для мокрых зон, душевых поддонов без поддона, кухонных фартуков, полов с подогревом и лестничных маршей. Покрывается 2-компонентным матовым полиуретановым лаком с нулевым водопоглощением.',
        'composition': 'Микроцемент тонкого помола, полимерные модификаторы, защитный PU-лак',
        'application_areas': 'Ванные комнаты, санузлы, полы, лестницы, столешницы, фасады',
        'image_url': '/static/images/mat_microcement.jpg',
        'order': 2,
    },
    {
        'slug': 'mural',
        'name': 'Художественная роспись & Фрески',
        'category': cat_mural,
        'badge': 'Авторский арт',
        'price_per_sqm': 7500,
        'material_cost_ratio': 0.25,
        'speed_sqm_per_day': 10,
        'short_desc': 'Ручная авторская роспись, панорамные фрески, графика и барельефы по эскизам Александра Попыкина.',
        'full_desc': 'Индивидуальное монументальное оформление стен и потолков. От масштабных абстрактных полотен и графических композиций до классической фресковой живописи по сырой штукатурке. Каждый проект разрабатывается персонально под архитектуру помещения художником Александром Попыкиным.',
        'composition': 'Акрилово-силикатные пигменты, минеральная основа, закрепляющие воски',
        'application_areas': 'Акцентные стены гостиных, атриумы, холлы отелей, рестораны, пентхаусы',
        'image_url': '/static/images/mat_mural.jpg',
        'order': 3,
    },
    {
        'slug': 'gold',
        'name': 'Золочение',
        'category': cat_gold,
        'badge': 'Сусальное золото / поталь',
        'price_per_sqm': 6200,
        'material_cost_ratio': 0.40,
        'speed_sqm_per_day': 15,
        'short_desc': 'Сусальное золото, поталь, деликатное окисление и благородная патина на архитектурных элементах.',
        'full_desc': 'Классические и современные техники золочения сусальным золотом и свободной поталью, архитектурное патинирование, деликатные металлические акценты на карнизах, лепнине и стеновых плоскостях.',
        'composition': 'Сусальное золото, поталь, закрепляющие лаки, защитные воски',
        'application_areas': 'Каминные порталы, карнизы, колонны, лепные розетки, акцентные арт-стены',
        'image_url': '/static/images/mat_gold.jpg',
        'order': 4,
    },
    {
        'slug': 'basrelief',
        'name': 'Скульптурные барельефы',
        'category': cat_relief,
        'badge': 'Авторский рельеф',
        'price_per_sqm': 8500,
        'material_cost_ratio': 0.30,
        'speed_sqm_per_day': 8,
        'short_desc': 'Ручная объемная лепка, скальные рельефы, гроты и архитектурная пластика стен по эскизам автора.',
        'full_desc': 'Создание уникальной скульптурной пластики прямо на стене объекта. Высокий и низкий рельеф, ботанические мотивы, природные скальные срезы, геометрическая деконструкция. Прочный армированный состав устойчив к механическим повреждениям.',
        'composition': 'Скульптурный гипс повышенной прочности, фиброволокно, мраморный наполнитель',
        'application_areas': 'Входные группы, гостиные, лестничные пролеты, рестораны, зоны ресепшн',
        'image_url': '/static/images/mat_basrelief.jpg',
        'order': 5,
    },
    {
        'slug': 'venetian',
        'name': 'Венецианская штукатурка',
        'category': cat_venice,
        'badge': 'Полированный мрамор',
        'price_per_sqm': 5200,
        'material_cost_ratio': 0.35,
        'speed_sqm_per_day': 18,
        'short_desc': 'Классическое зеркальное покрытие с эффектом глубины натурального камня и восковой полировкой.',
        'full_desc': 'Традиционная многослойная итальянская техника нанесения тончайших слоев известково-мраморной смеси. За счет полировки кельмой и нанесения пчелиного воска создается эффект оптической глубины, полупрозрачности и рисунка полированного каррарского мрамора или оникса.',
        'composition': 'Микронизированный мрамор, гашеная известь, натуральный пчелиный воск',
        'application_areas': 'Колонны, своды, коридоры, ванные комнаты, парадные залы',
        'image_url': '/static/images/mat_venetian.jpg',
        'order': 6,
    },
]

for m in materials_data:
    DecorativeMaterial.objects.update_or_create(
        slug=m['slug'],
        defaults=m
    )
print("Materials seeded successfully")

# 10. Partners Seed
from main.models import Partner, HomePageConfig

partners_data = [
    {
        'name': 'Бюро «Меганом»',
        'partner_type': 'Архитектурное бюро',
        'description': 'Совместные проекты отделки лобби и частных пентхаусов премиум-класса.',
        'order': 1,
    },
    {
        'name': 'WOWHAUS',
        'partner_type': 'Архитектура & Город',
        'description': 'Создание авторских фактур общественных и культурных пространств.',
        'order': 2,
    },
    {
        'name': 'Sminex',
        'partner_type': 'Девелопер клубных домов',
        'description': 'Отделка представительских входных групп и монументальные рельефы МОП.',
        'order': 3,
    },
    {
        'name': 'MR Group',
        'partner_type': 'Премиальный девелопмент',
        'description': 'Комплексный fit-out бизнес-залов, шоу-румов и акцентных арт-стен.',
        'order': 4,
    },
    {
        'name': 'Goldshell Paints',
        'partner_type': 'Производитель материалов',
        'description': 'Официальное технологическое партнерство по краскам и микроцементу.',
        'order': 5,
    },
    {
        'name': 'Artplay Studio',
        'partner_type': 'Интерьерный дизайн',
        'description': 'Интеграция станковой живописи Александра Попыкина в интерьерные проекты.',
        'order': 6,
    },
]

for p in partners_data:
    Partner.objects.get_or_create(name=p['name'], defaults=p)
print("Partners seeded successfully")

# 11. Home Page Config Seed
cfg = HomePageConfig.get_solo()
cfg.hero_eyebrow = ''
cfg.hero_title = 'Авторская декоративная отделка для ресторанов и частных интерьеров'
cfg.hero_subtitle = 'Фактурные покрытия, роспись и барельефы. От образца до реализации на объекте'
cfg.hero_bg_image_url = '/static/images/hero_plaster_texture.jpg'
cfg.portal1_title = 'Наши проекты'
cfg.portal1_link = '/projects/'
cfg.portal1_img_url = '/static/images/case_bar_coyote.jpg'
cfg.portal2_title = 'Декоративные покрытия, роспись стен и барельеф'
cfg.portal2_link = '/materials/'
cfg.portal2_img_url = '/static/images/mat_mural.jpg'
cfg.portal3_title = 'Арт-галерея'
cfg.portal3_link = '/gallery/'
cfg.portal3_img_url = '/static/images/art_canvas.jpg'
cfg.process_badge = 'Мастерская «ЭКИПАЖ»'
cfg.process_eyebrow = 'Процесс создания'
cfg.process_title = 'Мастерская и авторские техники'
cfg.about_title = 'О нас'
cfg.about_text = (
    'Мастерская «ЭКИПАЖ» объединяет многолетнюю художественную практику и инженерный подход к оформлению интерьеров. '
    'Творческий путь основателя студии Александра Попыкина начался с уличной графики и станковой живописи в 1998 году, '
    'а с 2011 года команда реализует комплексные художественно-декоративные проекты под ключ: от авторских минеральных '
    'покрытий и росписи стен до реставрации и интеграции предметов искусства в частные и общественные пространства.'
)
cfg.about_img_url = '/static/images/fresco_texture.jpg'
cfg.metric1_val = '25+'
cfg.metric1_lbl = 'лет практики в декоре и росписи'
cfg.metric2_val = '200+'
cfg.metric2_lbl = 'реализованных объектов'
cfg.metric3_val = '100%'
cfg.metric3_lbl = 'ручное нанесение мастерами'
cfg.restoration_eyebrow = ''
cfg.restoration_title = 'Реставрация'
cfg.restoration_desc = 'Восстановление архитектурных элементов, лепного декора, мебели, позолоты и авторских поверхностей на объектах любого масштаба.'
cfg.restoration_img_url = '/static/images/restoration_craft.jpg'
cfg.calc_guarantee_text = 'Бесплатный выезд технолога с образцами по Москве и МО • Замер и точная смета'
cfg.contact_phone = '+7 (903) 770-24-62'
cfg.contact_phone_secondary = '+7 (911) 012-89-90'
cfg.contact_email = 'welcome@equipage-studio.ru'
cfg.contact_address = 'Москва'
cfg.telegram_url = 'https://t.me/equipage_studio_bot'
cfg.whatsapp_url = 'https://max.ru/join/52a-vwqee0Fsv-cfgcfjsH06HNgoa7tsWYYL5uGqN-w'
if not hasattr(cfg, 'yandex_metrika_id') or cfg.yandex_metrika_id is None:
    cfg.yandex_metrika_id = ''
cfg.save()
print("HomePageConfig initialized with Equipage Studio defaults successfully")

print("All seed data created successfully!")
