# -*- coding:utf-8 -*-
import unittest
from app import create_app, db
from app.models import User, Role, Post, Comment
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

    def test_comment_like_and_favorite(self):
        # 添加一个用户
        r = Role.query.filter_by(name='User').first()
        self.assertIsNotNone(r)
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
        post_url = response.headers.get('Location')
        self.assertIsNotNone(post_url)

        # 获取文章ID
        post_id = post_url.split('/')[-1]

        # 为文章添加评论
        response = self.client.post(url_for('api.new_comment', id=post_id),
                                    headers=self.get_api_headers('zs@example.com', '111'),
                                    data=json.dumps({'body': 'This is a comment'}))
        self.assertTrue(response.status_code == 201)
        comment_url = response.headers.get('Location')
        self.assertIsNotNone(comment_url)

        # 获取评论ID
        comment_id = comment_url.split('/')[-1]

        # 测试对评论点赞
        response = self.client.post(url_for('api.like_comment', id=comment_id),
                                    headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['status'] == 'success')

        # 测试检查用户是否已点赞评论
        response = self.client.get(url_for('api.is_liked_comment', id=comment_id),
                                   headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['is_liked'] is True)

        # 测试取消对评论的点赞
        response = self.client.post(url_for('api.unlike_comment', id=comment_id),
                                    headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['status'] == 'success')

        # 测试检查用户是否已点赞评论（取消点赞后）
        response = self.client.get(url_for('api.is_liked_comment', id=comment_id),
                                   headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['is_liked'] is False)

        # 测试对评论收藏
        response = self.client.post(url_for('api.favorite_comment', id=comment_id),
                                    headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['status'] == 'success')

        # 测试检查用户是否已收藏评论
        response = self.client.get(url_for('api.is_favorited_comment', id=comment_id),
                                   headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['is_favorited'] is True)

        # 测试取消对评论的收藏
        response = self.client.post(url_for('api.unfavorite_comment', id=comment_id),
                                    headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['status'] == 'success')

        # 测试检查用户是否已收藏评论（取消收藏后）
        response = self.client.get(url_for('api.is_favorited_comment', id=comment_id),
                                   headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['is_favorited'] is False)

        # 重新点赞和收藏评论，以便测试查看功能
        self.client.post(url_for('api.like_comment', id=comment_id),
                         headers=self.get_api_headers('zs@example.com', '111'))
        self.client.post(url_for('api.favorite_comment', id=comment_id),
                         headers=self.get_api_headers('zs@example.com', '111'))

        # 测试查看用户点赞的所有评论
        response = self.client.get(url_for('api.get_user_liked_comments', id=u.id),
                                   headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['count'] == 1)

        # 测试查看用户收藏的所有评论
        response = self.client.get(url_for('api.get_user_favorited_comments', id=u.id),
                                   headers=self.get_api_headers('zs@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['count'] == 1)









