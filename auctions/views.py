from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from .models import Bid, Category, Comment, Listing, User


def index(request):
    return render(request, "auctions/index.html", {
        # give index.html access to variable listings which is equal to all Listings
        "listings": Listing.objects.all()
    })


# get info for this listing
def listing(request, listing_id):

    # get listing matching provided ID
    listing = Listing.objects.get(pk=listing_id)

    # if user making request is winner of listing & listing closed
    if request.user == listing.winner and listing.closed:
        # render message
        messages.success(request, "Congratulations, you won this auction!")

    # render listing page w/ listing
    return render(request, "auctions/listing.html", {
        # send this listing & it's comments to listing.html
        "listing": listing,
        "comments": listing.listing_comments.all()
    })


@login_required
def bid(request, listing_id):

    # get listing matching provided ID
    listing = Listing.objects.get(pk=listing_id)

    if request.method == "POST":
        # collect bid data & convert to decimal int
        bid = Decimal(request.POST.get('bid'))

        # get starting price originally entered by seller
        start_bid = listing.price

        # if listing has bids
        if listing.listing_bids.exists():
            # get first item in listing's bids (order descending so returns highest bid)
            # .bid normalizes to decimal
            highest_bid = listing.listing_bids.order_by('-bid').first().bid
        # else if listing has no bids, starting bid is the highest bid
        else:
            highest_bid = start_bid

        # render error message if bid is below starting or below highest bid
        if bid < start_bid or bid < highest_bid:
            return render(request, "auctions/listing.html", {
                "listing": listing,
                "message": "Bid too low.",
                "comments": listing.listing_comments.all()
            })
        # else create new bid object
        else:
            new_bid = Bid.objects.create(
                bid=bid,
                listing=listing,
                buyer=request.user
            )
            # update listing price to new bid amount
            listing.price = bid
            listing.save()

            # redirect to this listing's page
            return HttpResponseRedirect(reverse ("listing", args=(listing_id,)))
    # else if GET request, render this listing's page
    else:
        return render(request, "auctions/listing.html", {
            "listing": listing
        })


def category(request):

    # render categories page
    return render(request, "auctions/categories.html", {
        "categories": Category.objects.all()
    })


# get listings for this category
def category_listings(request, category):

    # get sepcific category
    category_object = Category.objects.get(pk=category)

    # get only the listings in this category
    listings = Listing.objects.filter(category=category_object)

    # render category_listings page
    return render(request, "auctions/category_listings.html", {
        "listings": listings,
        "category": category_object
    })


@login_required
def close_auction(request, listing_id):

    # get listing matching provided ID
    listing = Listing.objects.get(pk=listing_id)

    if request.method == "POST":

        # if user making request created this auction
        if request.user == listing.seller:
            # close auction
            listing.closed = True
            # get highest bid for listing
            highest_bid = listing.listing_bids.order_by('-bid').first()
            # if a highest bid exists
            if highest_bid:
                # get user who placed highest bid & mark as winner
                listing.winner = highest_bid.buyer
            # update listing
            listing.save()
            # redirect to this listing's page
            return HttpResponseRedirect(reverse("listing", args=(listing_id,)))

    # else if GET request, render this listing's page
    else:
        return render(request, "auctions/listing.html", {
            "listing": listing
        })


@login_required
def comment(request, listing_id):

    # get listing matching provided ID
    listing = Listing.objects.get(pk=listing_id)

    if request.method == "POST":
        # collect data from request.POST
        comment = request.POST.get('comment')

        new_comment = Comment.objects.create(
            comment=comment,
            listing=listing,
            user=request.user
        )
        # redirect to this listing
        return HttpResponseRedirect(reverse("listing", args=(listing.id,)))

    # else if GET request, render listing.html
    return render(request, "auctions/listing.html", {
        "listing": listing
    })


@login_required
def create(request):
    if request.method == "POST":
        # collect data from request.POST
        title = request.POST.get('title')
        description = request.POST.get('description')
        price = request.POST.get('price')
        image = request.POST.get('image')
        category_id = request.POST.get('category')
        category = Category.objects.get(pk=category_id)

        # add new listing to active listings
        new_listing = Listing.objects.create(
            title=title,
            description=description,
            price=price,
            image=image,
            category=category,
            seller=request.user
        )
        # redirect to new listing's page
        return HttpResponseRedirect(reverse("listing", args=(new_listing.id,)))

    # else if GET request, render create.html
    return render(request, "auctions/create.html", {
        "categories": Category.objects.all()
    })


@login_required
def watchlist(request):

    # render watchlist page
    return render(request, "auctions/watchlist.html", {
        "watchlistings": request.user.watchlist.all(),
        "message": "You do not have any items in your watchlist."
    })


@login_required
def watchlistings(request, listing_id):

    if request.method == "POST":
        # get listing matching provided ID
        listing = Listing.objects.get(pk=listing_id)

        # retrieve User object whose ID matches submitted form data
        watch = User.objects.get(pk=int(request.POST["watch"]))

        # if listing in watchlist
        if listing in watch.watchlist.all():
            # removes listing from watchlist
            watch.watchlist.remove(listing)
        else:
            # add listing to watchlist
            watch.watchlist.add(listing)

        # redirect user back to listing page; 'reverse' converts view name to url
        return HttpResponseRedirect(reverse("listing", args=(listing.id,)))

    # else if GET request, render watchlist page
    return render(request, "auctions/watchlist.html", {
        "watchlistings": request.user.watchlist.all()
    })


def login_view(request):
    if request.method == "POST":

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "auctions/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "auctions/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]

        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "auctions/register.html", {
                "message": "Passwords must match."
            })

        # Attempt to create new user
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "auctions/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "auctions/register.html")
