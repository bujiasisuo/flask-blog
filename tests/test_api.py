# -*- coding:utf-8 -*-
import unittest
from app import create_app, db
from app.models import User, Role, Post, Comment, Permission
from base64 import b64encode
from flask import url_for, json

class APITestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def get_api_headers(self, username, password):
        return {
            'Authorization': 'Basic ' + b64encode(
                (username + ':' + password).encode('utf-8')).decode('utf-8'),
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def test_no_auth(self):
        response = self.client.get(url_for('api.get_posts'),
                                   content_type='application/json')
        self.assertTrue(response.status_code == 200)

    def test_posts(self):
        # 添加一个用户
        r = Role.query.filter_by(name='User').first()
        self.assertIsNotNone(r)     # 角色非空
        u = User(email='zs@example.com', password='111', confirmed=True,
                 itsrole=r)
        db.session.add(u)
        db.session.commit()

        # 写一篇文章
        response = self.client.post(url_for('api.new_post'),
                                    headers=self.get_api_headers('zs@example.com', '111'),
                                    data=json.dumps({'title': 'blog',
                                                     'body': 'body of the blog'}))
        self.assertTrue(response.status_code == 201)
        url = response.headers.get('Location')
        self.assertIsNotNone(url)

        # 获取刚发布的文章,返回的数据是通过jsonify包装过的
        response = self.client.get(url, headers=self.get_api_headers('zs@example.com', '111'))
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response.status_code == 200)
        self.assertTrue(response_json['url'] == url)
        self.assertTrue(response_json['title'] == 'blog')


# ==================== 评论点赞功能测试 ====================

class CommentLikeTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()

        # 创建测试用户
        r = Role.query.filter_by(name='User').first()
        self.user1 = User(email='user1@example.com', password='111', confirmed=True, itsrole=r)
        self.user2 = User(email='user2@example.com', password='222', confirmed=True, itsrole=r)
        db.session.add_all([self.user1, self.user2])
        db.session.commit()

        # 创建测试文章
        self.post = Post(title='Test Post', body='Test body', author=self.user1)
        db.session.add(self.post)
        db.session.commit()

        # 创建测试评论
        self.comment = Comment(body='Test comment', post=self.post, author=self.user2)
        db.session.add(self.comment)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def get_api_headers(self, username, password):
        return {
            'Authorization': 'Basic ' + b64encode(
                (username + ':' + password).encode('utf-8')).decode('utf-8'),
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def test_like_comment_success(self):
        """测试点赞评论成功"""
        response = self.client.post(
            url_for('api.like_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['message'], 'Comment liked successfully')
        self.assertEqual(data['like_count'], 1)

    def test_like_comment_already_liked(self):
        """测试重复点赞评论（不应报错，只是不重复添加）"""
        # 第一次点赞
        self.client.post(
            url_for('api.like_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        # 第二次点赞
        response = self.client.post(
            url_for('api.like_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['like_count'], 1)  # 点赞数仍为1

    def test_unlike_comment_success(self):
        """测试取消点赞评论成功"""
        # 先点赞
        self.user1.like_comment(self.comment)
        # 再取消点赞
        response = self.client.delete(
            url_for('api.unlike_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['message'], 'Comment unliked successfully')
        self.assertEqual(data['like_count'], 0)

    def test_unlike_comment_not_liked(self):
        """测试取消未点赞的评论（不应报错）"""
        response = self.client.delete(
            url_for('api.unlike_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['like_count'], 0)

    def test_check_like_status_true(self):
        """测试检查点赞状态 - 已点赞"""
        self.user1.like_comment(self.comment)
        response = self.client.get(
            url_for('api.check_like_status', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertTrue(data['is_liking'])

    def test_check_like_status_false(self):
        """测试检查点赞状态 - 未点赞"""
        response = self.client.get(
            url_for('api.check_like_status', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertFalse(data['is_liking'])

    def test_like_comment_not_found(self):
        """测试点赞不存在的评论"""
        response = self.client.post(
            url_for('api.like_comment', id=9999),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 404)

    def test_like_comment_no_auth(self):
        """测试未认证时点赞评论"""
        response = self.client.post(url_for('api.like_comment', id=self.comment.id))
        self.assertEqual(response.status_code, 401)

    def test_multiple_users_like_comment(self):
        """测试多个用户点赞同一评论"""
        # user1 点赞
        self.client.post(
            url_for('api.like_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        # user2 点赞
        self.client.post(
            url_for('api.like_comment', id=self.comment.id),
            headers=self.get_api_headers('user2@example.com', '222')
        )
        # 检查点赞数
        response = self.client.get(
            url_for('api.get_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['like_count'], 2)


# ==================== 评论收藏功能测试 ====================

class CommentFavoriteTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()

        # 创建测试用户
        r = Role.query.filter_by(name='User').first()
        self.user1 = User(email='user1@example.com', password='111', confirmed=True, itsrole=r)
        self.user2 = User(email='user2@example.com', password='222', confirmed=True, itsrole=r)
        db.session.add_all([self.user1, self.user2])
        db.session.commit()

        # 创建测试文章
        self.post = Post(title='Test Post', body='Test body', author=self.user1)
        db.session.add(self.post)
        db.session.commit()

        # 创建测试评论
        self.comment = Comment(body='Test comment', post=self.post, author=self.user2)
        db.session.add(self.comment)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def get_api_headers(self, username, password):
        return {
            'Authorization': 'Basic ' + b64encode(
                (username + ':' + password).encode('utf-8')).decode('utf-8'),
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def test_favorite_comment_success(self):
        """测试收藏评论成功"""
        response = self.client.post(
            url_for('api.favorite_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['message'], 'Comment favorited successfully')
        self.assertEqual(data['favorite_count'], 1)

    def test_favorite_comment_already_favorited(self):
        """测试重复收藏评论（不应报错，只是不重复添加）"""
        # 第一次收藏
        self.client.post(
            url_for('api.favorite_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        # 第二次收藏
        response = self.client.post(
            url_for('api.favorite_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['favorite_count'], 1)  # 收藏数仍为1

    def test_unfavorite_comment_success(self):
        """测试取消收藏评论成功"""
        # 先收藏
        self.user1.favorite_comment(self.comment)
        # 再取消收藏
        response = self.client.delete(
            url_for('api.unfavorite_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['message'], 'Comment unfavorited successfully')
        self.assertEqual(data['favorite_count'], 0)

    def test_unfavorite_comment_not_favorited(self):
        """测试取消未收藏的评论（不应报错）"""
        response = self.client.delete(
            url_for('api.unfavorite_comment', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['favorite_count'], 0)

    def test_check_favorite_status_true(self):
        """测试检查收藏状态 - 已收藏"""
        self.user1.favorite_comment(self.comment)
        response = self.client.get(
            url_for('api.check_favorite_status', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertTrue(data['is_favoriting'])

    def test_check_favorite_status_false(self):
        """测试检查收藏状态 - 未收藏"""
        response = self.client.get(
            url_for('api.check_favorite_status', id=self.comment.id),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertFalse(data['is_favoriting'])

    def test_favorite_comment_not_found(self):
        """测试收藏不存在的评论"""
        response = self.client.post(
            url_for('api.favorite_comment', id=9999),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 404)

    def test_favorite_comment_no_auth(self):
        """测试未认证时收藏评论"""
        response = self.client.post(url_for('api.favorite_comment', id=self.comment.id))
        self.assertEqual(response.status_code, 401)


# ==================== 用户点赞/收藏列表测试 ====================

class UserCommentListTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()

        # 创建测试用户
        r = Role.query.filter_by(name='User').first()
        self.user1 = User(email='user1@example.com', password='111', confirmed=True, itsrole=r)
        self.user2 = User(email='user2@example.com', password='222', confirmed=True, itsrole=r)
        db.session.add_all([self.user1, self.user2])
        db.session.commit()

        # 创建测试文章
        self.post = Post(title='Test Post', body='Test body', author=self.user1)
        db.session.add(self.post)
        db.session.commit()

        # 创建多个测试评论
        self.comment1 = Comment(body='Comment 1', post=self.post, author=self.user2)
        self.comment2 = Comment(body='Comment 2', post=self.post, author=self.user2)
        self.comment3 = Comment(body='Comment 3', post=self.post, author=self.user2)
        db.session.add_all([self.comment1, self.comment2, self.comment3])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def get_api_headers(self, username, password):
        return {
            'Authorization': 'Basic ' + b64encode(
                (username + ':' + password).encode('utf-8')).decode('utf-8'),
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def test_get_user_liked_comments(self):
        """测试获取当前用户点赞的评论列表"""
        # 先点赞两个评论
        self.user1.like_comment(self.comment1)
        self.user1.like_comment(self.comment2)

        response = self.client.get(
            url_for('api.get_user_liked_comments'),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 2)
        self.assertEqual(len(data['comments']), 2)

    def test_get_user_liked_comments_empty(self):
        """测试获取当前用户点赞的评论列表（空列表）"""
        response = self.client.get(
            url_for('api.get_user_liked_comments'),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 0)
        self.assertEqual(len(data['comments']), 0)

    def test_get_user_favorite_comments(self):
        """测试获取当前用户收藏的评论列表"""
        # 先收藏两个评论
        self.user1.favorite_comment(self.comment1)
        self.user1.favorite_comment(self.comment3)

        response = self.client.get(
            url_for('api.get_user_favorite_comments'),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 2)
        self.assertEqual(len(data['comments']), 2)

    def test_get_user_favorite_comments_empty(self):
        """测试获取当前用户收藏的评论列表（空列表）"""
        response = self.client.get(
            url_for('api.get_user_favorite_comments'),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 0)
        self.assertEqual(len(data['comments']), 0)

    def test_get_user_liked_comments_by_id(self):
        """测试获取指定用户点赞的评论列表"""
        # user1 点赞两个评论
        self.user1.like_comment(self.comment1)
        self.user1.like_comment(self.comment2)

        # user2 查询 user1 的点赞列表
        response = self.client.get(
            url_for('api.get_user_liked_comments_by_id', id=self.user1.id),
            headers=self.get_api_headers('user2@example.com', '222')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 2)

    def test_get_user_favorite_comments_by_id(self):
        """测试获取指定用户收藏的评论列表"""
        # user1 收藏两个评论
        self.user1.favorite_comment(self.comment1)
        self.user1.favorite_comment(self.comment3)

        # user2 查询 user1 的收藏列表
        response = self.client.get(
            url_for('api.get_user_favorite_comments_by_id', id=self.user1.id),
            headers=self.get_api_headers('user2@example.com', '222')
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 2)

    def test_get_user_liked_comments_pagination(self):
        """测试用户点赞列表分页"""
        # 点赞多个评论
        self.user1.like_comment(self.comment1)
        self.user1.like_comment(self.comment2)
        self.user1.like_comment(self.comment3)

        # 获取第一页（每页2条）
        response = self.client.get(
            url_for('api.get_user_liked_comments', page=1),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(len(data['comments']), 2)
        self.assertIsNotNone(data['next'])
        self.assertIsNone(data['prev'])

        # 获取第二页
        response = self.client.get(
            url_for('api.get_user_liked_comments', page=2),
            headers=self.get_api_headers('user1@example.com', '111')
        )
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(len(data['comments']), 1)
        self.assertIsNone(data['next'])
        self.assertIsNotNone(data['prev'])

    def test_get_user_liked_comments_no_auth(self):
        """测试未认证时获取当前用户点赞列表"""
        response = self.client.get(url_for('api.get_user_liked_comments'))
        self.assertEqual(response.status_code, 401)

    def test_get_user_favorite_comments_no_auth(self):
        """测试未认证时获取当前用户收藏列表"""
        response = self.client.get(url_for('api.get_user_favorite_comments'))
        self.assertEqual(response.status_code, 401)


# ==================== 评论数据完整性测试 ====================

class CommentDataIntegrityTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()

        # 创建测试用户
        r = Role.query.filter_by(name='User').first()
        self.user = User(email='user@example.com', password='111', confirmed=True, itsrole=r)
        db.session.add(self.user)
        db.session.commit()

        # 创建测试文章
        self.post = Post(title='Test Post', body='Test body', author=self.user)
        db.session.add(self.post)
        db.session.commit()

        # 创建测试评论
        self.comment = Comment(body='Test comment', post=self.post, author=self.user)
        db.session.add(self.comment)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def get_api_headers(self, username, password):
        return {
            'Authorization': 'Basic ' + b64encode(
                (username + ':' + password).encode('utf-8')).decode('utf-8'),
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def test_comment_json_includes_like_count(self):
        """测试评论JSON包含点赞数"""
        self.user.like_comment(self.comment)
        response = self.client.get(
            url_for('api.get_comment', id=self.comment.id),
            headers=self.get_api_headers('user@example.com', '111')
        )
        data = json.loads(response.data.decode('utf-8'))
        self.assertIn('like_count', data)
        self.assertEqual(data['like_count'], 1)

    def test_comment_json_includes_favorite_count(self):
        """测试评论JSON包含收藏数"""
        self.user.favorite_comment(self.comment)
        response = self.client.get(
            url_for('api.get_comment', id=self.comment.id),
            headers=self.get_api_headers('user@example.com', '111')
        )
        data = json.loads(response.data.decode('utf-8'))
        self.assertIn('favorite_count', data)
        self.assertEqual(data['favorite_count'], 1)

    def test_comment_list_includes_counts(self):
        """测试评论列表包含点赞和收藏数"""
        self.user.like_comment(self.comment)
        self.user.favorite_comment(self.comment)
        response = self.client.get(
            url_for('api.get_comments'),
            headers=self.get_api_headers('user@example.com', '111')
        )
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(len(data['comments']), 1)
        self.assertIn('like_count', data['comments'][0])
        self.assertIn('favorite_count', data['comments'][0])
        self.assertEqual(data['comments'][0]['like_count'], 1)
        self.assertEqual(data['comments'][0]['favorite_count'], 1)


if __name__ == '__main__':
    unittest.main()