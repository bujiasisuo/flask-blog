# -*- coding:utf-8 -*-
import unittest
from app import create_app, db
from app.models import User, Role, Post, Comment, Permission, CommentLike, CommentFavorite
from base64 import b64encode
from flask import url_for, json


class CommentInteractionTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()
        
        # 创建测试用户
        self.user1 = self._create_user('user1@example.com', 'user1', 'password123')
        self.user2 = self._create_user('user2@example.com', 'user2', 'password123')
        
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

    def _create_user(self, email, username, password):
        role = Role.query.filter_by(name='User').first()
        user = User(email=email, username=username, password=password, confirmed=True, itsrole=role)
        db.session.add(user)
        db.session.commit()
        return user

    def get_api_headers(self, username, password):
        return {
            'Authorization': 'Basic ' + b64encode(
                (username + ':' + password).encode('utf-8')).decode('utf-8'),
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    # ==================== 点赞功能测试 ====================
    
    def test_like_comment_success(self):
        """测试成功点赞评论"""
        with self.app.test_request_context():
            response = self.client.post(
                '/api/v1_0/comments/%d/like' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['message'], 'Comment liked successfully')
        self.assertEqual(data['like_count'], 1)
        
        # 验证数据库状态
        self.assertTrue(self.user1.is_liking_comment(self.comment))

    def test_like_comment_already_liked(self):
        """测试重复点赞评论（幂等性）"""
        # 先点赞一次
        self.user1.like_comment(self.comment)
        
        # 再次点赞
        with self.app.test_request_context():
            response = self.client.post(
                '/api/v1_0/comments/%d/like' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        # 点赞数应该仍然是1
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['like_count'], 1)

    def test_like_comment_not_found(self):
        """测试点赞不存在的评论"""
        with self.app.test_request_context():
            response = self.client.post(
                '/api/v1_0/comments/99999/like',
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 404)

    def test_like_comment_without_auth(self):
        """测试未认证用户点赞评论"""
        response = self.client.post('/api/v1_0/comments/%d/like' % self.comment.id)
        # 匿名用户会被重定向或返回403，因为before_request会检查confirmed
        self.assertIn(response.status_code, [401, 403])

    def test_unlike_comment_success(self):
        """测试成功取消点赞评论"""
        # 先点赞
        self.user1.like_comment(self.comment)
        
        with self.app.test_request_context():
            response = self.client.delete(
                '/api/v1_0/comments/%d/like' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['message'], 'Comment unliked successfully')
        self.assertEqual(data['like_count'], 0)
        
        # 验证数据库状态
        self.assertFalse(self.user1.is_liking_comment(self.comment))

    def test_unlike_comment_not_liked(self):
        """测试取消未点赞的评论"""
        with self.app.test_request_context():
            response = self.client.delete(
                '/api/v1_0/comments/%d/like' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['like_count'], 0)

    def test_check_like_status_true(self):
        """测试检查点赞状态 - 已点赞"""
        self.user1.like_comment(self.comment)
        
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/comments/%d/like/status' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertTrue(data['is_liking'])

    def test_check_like_status_false(self):
        """测试检查点赞状态 - 未点赞"""
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/comments/%d/like/status' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertFalse(data['is_liking'])

    # ==================== 收藏功能测试 ====================
    
    def test_favorite_comment_success(self):
        """测试成功收藏评论"""
        with self.app.test_request_context():
            response = self.client.post(
                '/api/v1_0/comments/%d/favorite' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['message'], 'Comment favorited successfully')
        self.assertEqual(data['favorite_count'], 1)
        
        # 验证数据库状态
        self.assertTrue(self.user1.is_favoriting_comment(self.comment))

    def test_favorite_comment_already_favorited(self):
        """测试重复收藏评论（幂等性）"""
        # 先收藏一次
        self.user1.favorite_comment(self.comment)
        
        # 再次收藏
        with self.app.test_request_context():
            response = self.client.post(
                '/api/v1_0/comments/%d/favorite' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        # 收藏数应该仍然是1
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['favorite_count'], 1)

    def test_favorite_comment_not_found(self):
        """测试收藏不存在的评论"""
        with self.app.test_request_context():
            response = self.client.post(
                '/api/v1_0/comments/99999/favorite',
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 404)

    def test_unfavorite_comment_success(self):
        """测试成功取消收藏评论"""
        # 先收藏
        self.user1.favorite_comment(self.comment)
        
        with self.app.test_request_context():
            response = self.client.delete(
                '/api/v1_0/comments/%d/favorite' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['message'], 'Comment unfavorited successfully')
        self.assertEqual(data['favorite_count'], 0)
        
        # 验证数据库状态
        self.assertFalse(self.user1.is_favoriting_comment(self.comment))

    def test_check_favorite_status_true(self):
        """测试检查收藏状态 - 已收藏"""
        self.user1.favorite_comment(self.comment)
        
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/comments/%d/favorite/status' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertTrue(data['is_favoriting'])

    def test_check_favorite_status_false(self):
        """测试检查收藏状态 - 未收藏"""
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/comments/%d/favorite/status' % self.comment.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertFalse(data['is_favoriting'])

    # ==================== 列表查询测试 ====================
    
    def test_get_user_liked_comments(self):
        """测试获取用户点赞的评论列表"""
        # 创建多个评论并点赞
        comment2 = Comment(body='Second comment', post=self.post, author=self.user2)
        db.session.add(comment2)
        db.session.commit()
        
        self.user1.like_comment(self.comment)
        self.user1.like_comment(comment2)
        
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/users/%d/liked-comments' % self.user1.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 2)
        self.assertEqual(len(data['comments']), 2)

    def test_get_user_liked_comments_empty(self):
        """测试获取用户点赞的评论列表 - 空列表"""
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/users/%d/liked-comments' % self.user1.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 0)
        self.assertEqual(len(data['comments']), 0)

    def test_get_user_liked_comments_pagination(self):
        """测试获取用户点赞的评论列表 - 分页"""
        # 创建多个评论并点赞
        for i in range(15):
            c = Comment(body='Comment %d' % i, post=self.post, author=self.user2)
            db.session.add(c)
            db.session.commit()
            self.user1.like_comment(c)
        
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/users/%d/liked-comments?per_page=10' % self.user1.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 15)
        self.assertEqual(len(data['comments']), 10)
        self.assertIsNotNone(data['next'])

    def test_get_user_favorite_comments(self):
        """测试获取用户收藏的评论列表"""
        # 创建多个评论并收藏
        comment2 = Comment(body='Second comment', post=self.post, author=self.user2)
        db.session.add(comment2)
        db.session.commit()
        
        self.user1.favorite_comment(self.comment)
        self.user1.favorite_comment(comment2)
        
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/users/%d/favorite-comments' % self.user1.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 2)
        self.assertEqual(len(data['comments']), 2)

    def test_get_user_favorite_comments_empty(self):
        """测试获取用户收藏的评论列表 - 空列表"""
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/users/%d/favorite-comments' % self.user1.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 0)
        self.assertEqual(len(data['comments']), 0)

    def test_get_user_favorite_comments_pagination(self):
        """测试获取用户收藏的评论列表 - 分页"""
        # 创建多个评论并收藏
        for i in range(15):
            c = Comment(body='Comment %d' % i, post=self.post, author=self.user2)
            db.session.add(c)
            db.session.commit()
            self.user1.favorite_comment(c)
        
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/users/%d/favorite-comments?per_page=10' % self.user1.id,
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['count'], 15)
        self.assertEqual(len(data['comments']), 10)
        self.assertIsNotNone(data['next'])

    def test_get_user_liked_comments_user_not_found(self):
        """测试获取不存在用户的点赞列表"""
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/users/99999/liked-comments',
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 404)

    def test_get_user_favorite_comments_user_not_found(self):
        """测试获取不存在用户的收藏列表"""
        with self.app.test_request_context():
            response = self.client.get(
                '/api/v1_0/users/99999/favorite-comments',
                headers=self.get_api_headers('user1@example.com', 'password123')
            )
        self.assertEqual(response.status_code, 404)

    # ==================== 模型方法测试 ====================
    
    def test_user_like_comment_model_method(self):
        """测试用户模型的点赞方法"""
        self.assertFalse(self.user1.is_liking_comment(self.comment))
        
        self.user1.like_comment(self.comment)
        self.assertTrue(self.user1.is_liking_comment(self.comment))
        
        self.user1.unlike_comment(self.comment)
        self.assertFalse(self.user1.is_liking_comment(self.comment))

    def test_user_favorite_comment_model_method(self):
        """测试用户模型的收藏方法"""
        self.assertFalse(self.user1.is_favoriting_comment(self.comment))
        
        self.user1.favorite_comment(self.comment)
        self.assertTrue(self.user1.is_favoriting_comment(self.comment))
        
        self.user1.unfavorite_comment(self.comment)
        self.assertFalse(self.user1.is_favoriting_comment(self.comment))

    def test_comment_like_count(self):
        """测试评论点赞计数"""
        self.assertEqual(self.comment.likers.count(), 0)
        
        self.user1.like_comment(self.comment)
        self.assertEqual(self.comment.likers.count(), 1)
        
        self.user2.like_comment(self.comment)
        self.assertEqual(self.comment.likers.count(), 2)

    def test_comment_favorite_count(self):
        """测试评论收藏计数"""
        self.assertEqual(self.comment.favoriters.count(), 0)
        
        self.user1.favorite_comment(self.comment)
        self.assertEqual(self.comment.favoriters.count(), 1)
        
        self.user2.favorite_comment(self.comment)
        self.assertEqual(self.comment.favoriters.count(), 2)

    def test_comment_to_json_includes_counts(self):
        """测试评论JSON包含点赞和收藏数量"""
        self.user1.like_comment(self.comment)
        self.user1.favorite_comment(self.comment)
        
        json_data = self.comment.to_json()
        self.assertIn('like_count', json_data)
        self.assertIn('favorite_count', json_data)
        self.assertEqual(json_data['like_count'], 1)
        self.assertEqual(json_data['favorite_count'], 1)

    def test_cascade_delete_comment_removes_likes(self):
        """测试删除评论时级联删除点赞记录"""
        self.user1.like_comment(self.comment)
        comment_id = self.comment.id
        
        db.session.delete(self.comment)
        db.session.commit()
        
        # 验证点赞记录也被删除
        like = CommentLike.query.filter_by(comment_id=comment_id).first()
        self.assertIsNone(like)

    def test_cascade_delete_comment_removes_favorites(self):
        """测试删除评论时级联删除收藏记录"""
        self.user1.favorite_comment(self.comment)
        comment_id = self.comment.id
        
        db.session.delete(self.comment)
        db.session.commit()
        
        # 验证收藏记录也被删除
        favorite = CommentFavorite.query.filter_by(comment_id=comment_id).first()
        self.assertIsNone(favorite)

    def test_cascade_delete_user_removes_likes(self):
        """测试删除用户时级联删除点赞记录"""
        self.user1.like_comment(self.comment)
        user_id = self.user1.id
        
        db.session.delete(self.user1)
        db.session.commit()
        
        # 验证点赞记录也被删除
        like = CommentLike.query.filter_by(user_id=user_id).first()
        self.assertIsNone(like)

    def test_cascade_delete_user_removes_favorites(self):
        """测试删除用户时级联删除收藏记录"""
        self.user1.favorite_comment(self.comment)
        user_id = self.user1.id
        
        db.session.delete(self.user1)
        db.session.commit()
        
        # 验证收藏记录也被删除
        favorite = CommentFavorite.query.filter_by(user_id=user_id).first()
        self.assertIsNone(favorite)


if __name__ == '__main__':
    unittest.main()
