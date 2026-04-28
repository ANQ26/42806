from app import create_app, db
from app.models import User, Anime, Category, Rating, Favorite, WatchHistory, Comment

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Anime': Anime,
        'Category': Category,
        'Rating': Rating,
        'Favorite': Favorite,
        'WatchHistory': WatchHistory,
        'Comment': Comment
    }

@app.cli.command()
def init_db():
    db.create_all()
    print('数据库初始化完成')

@app.cli.command()
def seed_data():
    from werkzeug.security import generate_password_hash
    
    categories = [
        Category(name='动作', description='热血战斗类动漫'),
        Category(name='冒险', description='奇幻冒险类动漫'),
        Category(name='喜剧', description='搞笑轻松类动漫'),
        Category(name='剧情', description='剧情向动漫'),
        Category(name='奇幻', description='魔法奇幻类动漫'),
        Category(name='爱情', description='恋爱爱情类动漫'),
        Category(name='科幻', description='科幻未来类动漫'),
        Category(name='悬疑', description='推理悬疑类动漫'),
        Category(name='恐怖', description='惊悚恐怖类动漫'),
        Category(name='日常', description='日常生活类动漫'),
        Category(name='校园', description='校园青春类动漫'),
        Category(name='运动', description='体育运动类动漫'),
        Category(name='音乐', description='音乐偶像类动漫'),
        Category(name='美食', description='美食料理类动漫'),
        Category(name='历史', description='历史时代类动漫'),
        Category(name='军事', description='军事战争类动漫'),
        Category(name='热血', description='热血励志类动漫'),
        Category(name='治愈', description='温馨治愈类动漫'),
    ]
    
    for cat in categories:
        db.session.add(cat)
    
    try:
        db.session.commit()
        print('分类数据添加完成')
    except Exception as e:
        db.session.rollback()
        print(f'添加分类失败: {e}')
    
    test_user = User(
        username='testuser',
        email='test@example.com',
        nickname='测试用户',
        password_hash=generate_password_hash('123456')
    )
    db.session.add(test_user)
    
    try:
        db.session.commit()
        print('测试用户创建完成')
    except Exception as e:
        db.session.rollback()
        print(f'创建测试用户失败: {e}')
    
    print('数据初始化完成')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
