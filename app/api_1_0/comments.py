# -*- coding:utf-8 -*-
from flask import jsonify, request, url_for, g
from . import api
from ..models import Post, User, Comment, Permission, CommentLike, CommentFavorite
from .decorators import permission_required
from app import db

# 所有的评论
@api.route('/comments')
def get_comments():
    page = request.args.get('page', 1, type=int)
    pagination = Comment.query.paginate(page=page, per_page=10, error_out=False)
    comments = pagination.items
    prev = None
    if pagination.has_prev:
        prev = url_for('api.get_comments', page=page - 1, _external=True)
    next = None
    if pagination.has_next:
        next = url_for('api.get_comments', page=page + 1, _external=True)
    return jsonify({
        'comments': [comment.to_json() for comment in comments],
        'prev': prev,
        'next': next,
        'count': pagination.total
    })

# 具体一条评论
@api.route('/comments/<int:id>')
def get_comment(id):
    comment = Comment.query.get_or_404(id)
    return jsonify(comment.to_json())

# 某篇文章的所有评论
@api.route('/posts/<int:id>/comments')
def get_post_comments(id):
    post = Post.query.get_or_404(id)
    page = request.args.get('page', 1, type=int)
    pagination = post.comments.order_by(Comment.timestamp.desc()).paginate(page=page, per_page=10, error_out=False)
    comments = pagination.items
    prev = None
    if pagination.has_prev:
        prev = url_for('api.get_post_comments', id=id, page=page - 1, _external=True)
    next = None
    if pagination.has_next:
        next = url_for('api.get_post_comments', id=id, page=page + 1, _external=True)
    return jsonify({
        'comments': [comment.to_json() for comment in comments],
        'prev': prev,
        'next': next,
        'count': pagination.total
    })

# 发表某篇文章的评论
@api.route('/posts/<int:id>/comments', methods=['POST'])
@permission_required(Permission.COMMENT)
def new_comment(id):
    comment = Comment.from_json(request.json)
    post = Post.query.get_or_404(id)
    comment.post = post
    comment.author = g.current_user
    db.session.add(comment)
    db.session.commit()
    return jsonify(comment.to_json()), 201, {'Location': url_for('api.get_comment', id=comment.id, _external=True)}


# ==================== 评论点赞功能 ====================

# 点赞评论
@api.route('/comments/<int:id>/like', methods=['POST'])
@permission_required(Permission.COMMENT)
def like_comment(id):
    comment = Comment.query.get_or_404(id)
    g.current_user.like_comment(comment)
    return jsonify({
        'message': 'Comment liked successfully',
        'like_count': comment.likers.count()
    }), 200


# 取消点赞评论
@api.route('/comments/<int:id>/like', methods=['DELETE'])
@permission_required(Permission.COMMENT)
def unlike_comment(id):
    comment = Comment.query.get_or_404(id)
    g.current_user.unlike_comment(comment)
    return jsonify({
        'message': 'Comment unliked successfully',
        'like_count': comment.likers.count()
    }), 200


# 检查当前用户是否点赞了该评论
@api.route('/comments/<int:id>/like/status')
@permission_required(Permission.COMMENT)
def check_like_status(id):
    comment = Comment.query.get_or_404(id)
    is_liking = g.current_user.is_liking_comment(comment)
    return jsonify({
        'is_liking': is_liking
    }), 200


# ==================== 评论收藏功能 ====================

# 收藏评论
@api.route('/comments/<int:id>/favorite', methods=['POST'])
@permission_required(Permission.COMMENT)
def favorite_comment(id):
    comment = Comment.query.get_or_404(id)
    g.current_user.favorite_comment(comment)
    return jsonify({
        'message': 'Comment favorited successfully',
        'favorite_count': comment.favoriters.count()
    }), 200


# 取消收藏评论
@api.route('/comments/<int:id>/favorite', methods=['DELETE'])
@permission_required(Permission.COMMENT)
def unfavorite_comment(id):
    comment = Comment.query.get_or_404(id)
    g.current_user.unfavorite_comment(comment)
    return jsonify({
        'message': 'Comment unfavorited successfully',
        'favorite_count': comment.favoriters.count()
    }), 200


# 检查当前用户是否收藏了该评论
@api.route('/comments/<int:id>/favorite/status')
@permission_required(Permission.COMMENT)
def check_favorite_status(id):
    comment = Comment.query.get_or_404(id)
    is_favoriting = g.current_user.is_favoriting_comment(comment)
    return jsonify({
        'is_favoriting': is_favoriting
    }), 200


# ==================== 用户点赞/收藏列表 ====================

# 获取当前用户点赞的所有评论
@api.route('/user/liked-comments')
@permission_required(Permission.COMMENT)
def get_user_liked_comments():
    page = request.args.get('page', 1, type=int)
    pagination = g.current_user.liked_comments.order_by(CommentLike.timestamp.desc()).paginate(
        page=page, per_page=10, error_out=False)
    likes = pagination.items
    prev = None
    if pagination.has_prev:
        prev = url_for('api.get_user_liked_comments', page=page - 1, _external=True)
    next = None
    if pagination.has_next:
        next = url_for('api.get_user_liked_comments', page=page + 1, _external=True)
    return jsonify({
        'comments': [like.comment.to_json() for like in likes],
        'prev': prev,
        'next': next,
        'count': pagination.total
    })


# 获取当前用户收藏的所有评论
@api.route('/user/favorite-comments')
@permission_required(Permission.COMMENT)
def get_user_favorite_comments():
    page = request.args.get('page', 1, type=int)
    pagination = g.current_user.favorite_comments.order_by(CommentFavorite.timestamp.desc()).paginate(
        page=page, per_page=10, error_out=False)
    favorites = pagination.items
    prev = None
    if pagination.has_prev:
        prev = url_for('api.get_user_favorite_comments', page=page - 1, _external=True)
    next = None
    if pagination.has_next:
        next = url_for('api.get_user_favorite_comments', page=page + 1, _external=True)
    return jsonify({
        'comments': [favorite.comment.to_json() for favorite in favorites],
        'prev': prev,
        'next': next,
        'count': pagination.total
    })


# 获取指定用户点赞的所有评论
@api.route('/users/<int:id>/liked-comments')
def get_user_liked_comments_by_id(id):
    user = User.query.get_or_404(id)
    page = request.args.get('page', 1, type=int)
    pagination = user.liked_comments.order_by(CommentLike.timestamp.desc()).paginate(
        page=page, per_page=10, error_out=False)
    likes = pagination.items
    prev = None
    if pagination.has_prev:
        prev = url_for('api.get_user_liked_comments_by_id', id=id, page=page - 1, _external=True)
    next = None
    if pagination.has_next:
        next = url_for('api.get_user_liked_comments_by_id', id=id, page=page + 1, _external=True)
    return jsonify({
        'comments': [like.comment.to_json() for like in likes],
        'prev': prev,
        'next': next,
        'count': pagination.total
    })


# 获取指定用户收藏的所有评论
@api.route('/users/<int:id>/favorite-comments')
def get_user_favorite_comments_by_id(id):
    user = User.query.get_or_404(id)
    page = request.args.get('page', 1, type=int)
    pagination = user.favorite_comments.order_by(CommentFavorite.timestamp.desc()).paginate(
        page=page, per_page=10, error_out=False)
    favorites = pagination.items
    prev = None
    if pagination.has_prev:
        prev = url_for('api.get_user_favorite_comments_by_id', id=id, page=page - 1, _external=True)
    next = None
    if pagination.has_next:
        next = url_for('api.get_user_favorite_comments_by_id', id=id, page=page + 1, _external=True)
    return jsonify({
        'comments': [favorite.comment.to_json() for favorite in favorites],
        'prev': prev,
        'next': next,
        'count': pagination.total
    })