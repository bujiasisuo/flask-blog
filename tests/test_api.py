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

    def test_like_comment(self):
        r = Role.query.filter_by(name='User').first()
        u = User(email='like_test@example.com', password='111', confirmed=True, itsrole=r)
        u2 = User(email='like_test2@example.com', password='111', confirmed=True, itsrole=r)
        db.session.add_all([u, u2])
        db.session.commit()
        
        p = Post(title='test', body='test body', author=u)
        db.session.add(p)
        db.session.commit()
        
        c = Comment(body='test comment', post=p, author=u2)
        db.session.add(c)
        db.session.commit()
        
        response = self.client.post(
            url_for('api.like_comment', id=c.id),
            headers=self.get_api_headers('like_test@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['success'])
        self.assertTrue(response_json['like_count'] == 1)

    def test_unlike_comment(self):
        r = Role.query.filter_by(name='User').first()
        u = User(email='unlike_test@example.com', password='111', confirmed=True, itsrole=r)
        u2 = User(email='unlike_test2@example.com', password='111', confirmed=True, itsrole=r)
        db.session.add_all([u, u2])
        db.session.commit()
        
        p = Post(title='test', body='test body', author=u)
        db.session.add(p)
        db.session.commit()
        
        c = Comment(body='test comment', post=p, author=u2)
        db.session.add(c)
        db.session.commit()
        
        self.client.post(
            url_for('api.like_comment', id=c.id),
            headers=self.get_api_headers('unlike_test@example.com', '111'))
        
        response = self.client.post(
            url_for('api.unlike_comment', id=c.id),
            headers=self.get_api_headers('unlike_test@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['success'])
        self.assertTrue(response_json['like_count'] == 0)

    def test_favorite_comment(self):
        r = Role.query.filter_by(name='User').first()
        u = User(email='fav_test@example.com', password='111', confirmed=True, itsrole=r)
        u2 = User(email='fav_test2@example.com', password='111', confirmed=True, itsrole=r)
        db.session.add_all([u, u2])
        db.session.commit()
        
        p = Post(title='test', body='test body', author=u)
        db.session.add(p)
        db.session.commit()
        
        c = Comment(body='test comment', post=p, author=u2)
        db.session.add(c)
        db.session.commit()
        
        response = self.client.post(
            url_for('api.favorite_comment', id=c.id),
            headers=self.get_api_headers('fav_test@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['success'])
        self.assertTrue(response_json['favorite_count'] == 1)

    def test_unfavorite_comment(self):
        r = Role.query.filter_by(name='User').first()
        u = User(email='unfav_test@example.com', password='111', confirmed=True, itsrole=r)
        u2 = User(email='unfav_test2@example.com', password='111', confirmed=True, itsrole=r)
        db.session.add_all([u, u2])
        db.session.commit()
        
        p = Post(title='test', body='test body', author=u)
        db.session.add(p)
        db.session.commit()
        
        c = Comment(body='test comment', post=p, author=u2)
        db.session.add(c)
        db.session.commit()
        
        self.client.post(
            url_for('api.favorite_comment', id=c.id),
            headers=self.get_api_headers('unfav_test@example.com', '111'))
        
        response = self.client.post(
            url_for('api.unfavorite_comment', id=c.id),
            headers=self.get_api_headers('unfav_test@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['success'])
        self.assertTrue(response_json['favorite_count'] == 0)

    def test_get_user_liked_comments(self):
        r = Role.query.filter_by(name='User').first()
        u = User(email='liked_list@example.com', password='111', confirmed=True, itsrole=r)
        u2 = User(email='liked_list2@example.com', password='111', confirmed=True, itsrole=r)
        db.session.add_all([u, u2])
        db.session.commit()
        
        p = Post(title='test', body='test body', author=u2)
        db.session.add(p)
        db.session.commit()
        
        c = Comment(body='test comment', post=p, author=u2)
        db.session.add(c)
        db.session.commit()
        
        self.client.post(
            url_for('api.like_comment', id=c.id),
            headers=self.get_api_headers('liked_list@example.com', '111'))
        
        response = self.client.get(
            url_for('api.get_user_liked_comments', id=u.id),
            headers=self.get_api_headers('liked_list@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['count'] == 1)

    def test_get_user_favorited_comments(self):
        r = Role.query.filter_by(name='User').first()
        u = User(email='fav_list@example.com', password='111', confirmed=True, itsrole=r)
        u2 = User(email='fav_list2@example.com', password='111', confirmed=True, itsrole=r)
        db.session.add_all([u, u2])
        db.session.commit()
        
        p = Post(title='test', body='test body', author=u2)
        db.session.add(p)
        db.session.commit()
        
        c = Comment(body='test comment', post=p, author=u2)
        db.session.add(c)
        db.session.commit()
        
        self.client.post(
            url_for('api.favorite_comment', id=c.id),
            headers=self.get_api_headers('fav_list@example.com', '111'))
        
        response = self.client.get(
            url_for('api.get_user_favorited_comments', id=u.id),
            headers=self.get_api_headers('fav_list@example.com', '111'))
        self.assertTrue(response.status_code == 200)
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['count'] == 1)

    def test_duplicate_like(self):
        r = Role.query.filter_by(name='User').first()
        u = User(email='dup_like@example.com', password='111', confirmed=True, itsrole=r)
        u2 = User(email='dup_like2@example.com', password='111', confirmed=True, itsrole=r)
        db.session.add_all([u, u2])
        db.session.commit()
        
        p = Post(title='test', body='test body', author=u)
        db.session.add(p)
        db.session.commit()
        
        c = Comment(body='test comment', post=p, author=u2)
        db.session.add(c)
        db.session.commit()
        
        self.client.post(
            url_for('api.like_comment', id=c.id),
            headers=self.get_api_headers('dup_like@example.com', '111'))
        
        self.client.post(
            url_for('api.like_comment', id=c.id),
            headers=self.get_api_headers('dup_like@example.com', '111'))
        
        response = self.client.get(
            url_for('api.get_comment', id=c.id),
            headers=self.get_api_headers('dup_like@example.com', '111'))
        response_json = json.loads(response.data.decode('utf-8'))
        self.assertTrue(response_json['like_count'] == 1)









