from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.core.paginator import Paginator

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, UserEditForm
from .models import Category, Comment, Post

User = get_user_model()


def visible_posts(posts):
    """Возвращает только публикации, доступные всем посетителям."""
    return (
        posts.select_related("author", "category", "location")
        .annotate(comment_count=Count("comments"))
        .filter(
            is_published=True,
            pub_date__lte=now(),
            category__is_published=True,
        )
        .order_by("-pub_date")
    )


def paginate_posts(request, posts):
    paginator = Paginator(posts, POSTS_BY_PAGE)
    return paginator.get_page(request.GET.get("page"))


def index(request):
    page_obj = paginate_posts(request, visible_posts(Post.objects.all()))
    return render(request, "blog/index.html", {"page_obj": page_obj})


def post_detail(request, post_id):
    post = get_object_or_404(
        Post.objects.select_related("author", "category", "location").annotate(
            comment_count=Count("comments")
        ),
        pk=post_id,
    )
    is_author = request.user.is_authenticated and request.user == post.author
    is_available = (
        post.is_published
        and post.pub_date <= now()
        and post.category is not None
        and post.category.is_published
    )
    if not is_author and not is_available:
        raise Http404("Публикация не найдена")

    context = {
        "post": post,
        "comments": post.comments.select_related("author").all(),
        "form": CommentForm(),
    }
    return render(request, "blog/detail.html", context)


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )
    posts = visible_posts(category.posts.all())
    page_obj = paginate_posts(request, posts)
    return render(
        request,
        "blog/category.html",
        {"page_obj": page_obj, "category": category},
    )


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    posts = Post.objects.filter(author=profile_user)
    if request.user != profile_user:
        posts = visible_posts(posts)
    else:
        posts = (
            posts.select_related("author", "category", "location")
            .annotate(comment_count=Count("comments"))
            .order_by("-pub_date")
        )
    page_obj = paginate_posts(request, posts)
    return render(
        request,
        "blog/profile.html",
        {"profile": profile_user, "page_obj": page_obj},
    )


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect("blog:profile", username=request.user.username)
    return render(request, "blog/create.html", {"form": form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect("blog:post_detail", post_id=post.pk)
    form = PostForm(
        request.POST or None,
        request.FILES or None,
        instance=post,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("blog:post_detail", post_id=post.pk)
    return render(request, "blog/create.html", {"form": form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect("blog:post_detail", post_id=post.pk)
    form = PostForm(instance=post)
    if request.method == "POST":
        post.delete()
        return redirect("blog:index")
    return render(request, "blog/create.html", {"form": form})


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    form = CommentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return redirect("blog:post_detail", post_id=post.pk)
    return redirect("blog:post_detail", post_id=post.pk)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if comment.author != request.user:
        return redirect("blog:post_detail", post_id=post_id)
    form = CommentForm(request.POST or None, instance=comment)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("blog:post_detail", post_id=post_id)
    return render(
        request,
        "blog/comment.html",
        {"form": form, "comment": comment},
    )


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if comment.author != request.user:
        return redirect("blog:post_detail", post_id=post_id)
    if request.method == "POST":
        comment.delete()
        return redirect("blog:post_detail", post_id=post_id)
    return render(
        request,
        "blog/comment.html",
        {"comment": comment},
    )


@login_required
def edit_profile(request):
    form = UserEditForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("blog:profile", username=request.user.username)
    return render(request, "blog/user.html", {"form": form})


def registration(request):
    """Создаёт учётную запись нового пользователя."""
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        from django.contrib.auth import login

        login(request, user)
        return redirect("blog:index")
    return render(request, "registration/registration_form.html", {"form": form})
