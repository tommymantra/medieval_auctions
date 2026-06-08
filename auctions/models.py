from django.contrib.auth.models import AbstractUser
from django.db import models

# represents each user of app
class User(AbstractUser):
    # user can watch many listings & vice-versa, blank=True allows user to have empty watchlist
    # 'Listing' as string instead of class breaks circular dependency, tells Django resolve later
    watchlist = models.ManyToManyField('Listing', blank=True, related_name="user_watches")


# categories
class Category(models.Model):
    title = models.CharField(max_length=30)
    class Meta:
        verbose_name_plural = "Categories"

    # string representation of category
    def __str__(self):
        return f"{self.title}"


# listings
class Listing(models.Model):
    # properties of Listing to keep track of
    title = models.CharField(max_length=80)
    description = models.TextField()
    # starting price
    price = models.DecimalField(max_digits=16, decimal_places=2)
    # define image URL field, can leave blank
    image = models.URLField(blank=True, null=True)
    # references Category table, if category's deleted --> does not delete listing
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    # references User table, if user deleted --> user's listings delete
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_listings")
    # True if auction is closed, False if still active
    closed = models.BooleanField(default=False)
    # references User table, if winner's account is deleted --> does not delete listing, allows no winner
    winner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="user_winnings")

    def __str__(self):
        return f"{self.title}"


# bids
class Bid(models.Model):
    # references User table, if user deleted --> user's bids delete
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_bids")
    # references Listing table, if listing deleted --> listing's bids delete
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="listing_bids")
    bid = models.DecimalField(max_digits=16, decimal_places=2)

    def __str__ (self):
        return f"Bid on {self.listing.title} by {self.buyer}"


# comments
class Comment(models.Model):
    # references Listing table, if listing's deleted --> listing's comments delete
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="listing_comments")
    # references User table, if user deleted --> user's comments delete
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_comments")
    comment = models.TextField()

    def __str__(self):
        return f"Comment on {self.listing.title} by {self.user}"
