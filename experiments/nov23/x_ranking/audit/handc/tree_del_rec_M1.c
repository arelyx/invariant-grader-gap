void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
void assume_cycle_if_not(int cond)
{
  if (!cond)
  {
    __r_seen = 0;
    while (1)
    {
      {
        long long __r = (m - i);
        assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
        __r_prev = __r;
        __r_seen = 1;
      }
      ;
    }

  }
}

struct node
{
  int data;
  struct node *left;
  struct node *right;
};
struct node *nondet_tree()
{
  if (__VERIFIER_nondet_bool())
  {
    return 0;
  }
  else
  {
    struct node *n = (struct node *) malloc(sizeof(struct node));
    n->data = __VERIFIER_nondet_int();
    n->left = nondet_tree();
    n->right = nondet_tree();
    return n;
  }
}

int min(struct node *n)
{
  if (!n)
  {
    return 2147483647;
  }
  else
  {
    int a = n->data;
    int b = min(n->left);
    int c = min(n->right);
    if ((b <= a) && (b <= c))
    {
      return b;
    }
    if ((c <= a) && (c <= b))
    {
      return c;
    }
    return a;
  }
}

struct node *tree_del(struct node *t, int *min)
{
  struct node *r;
  if (!t->left)
  {
    *min = t->data;
    r = t->right;
    free(t);
    return r;
  }
  else
  {
    t->left = tree_del(t->left, min);
    return t;
  }
}

int tree_inorder(struct node *t, int *a, int i)
{
  if (!t)
  {
    return i;
  }
  else
  {
    i = tree_inorder(t->left, a, i);
    a[i++] = t->data;
    i = tree_inorder(t->right, a, i);
    return i;
  }
}

int size(struct node *t)
{
  if (!t)
  {
    return 0;
  }
  else
  {
    return (size(t->left) + size(t->right)) + 1;
  }
}

void task(struct node *t)
{
  int a = min(t);
  int b;
  int n = size(t);
  assume_cycle_if_not(n != 0);
  int *x = calloc(n, sizeof(int));
  tree_inorder(t, x, n);
  struct node *r = tree_del(t, &b);
  int m = size(t);
  int *y = calloc(n, sizeof(int));
  tree_inorder(t, y, m);
  ;
  int i;
  for (i = 0; i < m; i++)
  {
    ;
  }

  free(x);
  free(y);
}

int main()
{
  task(nondet_tree());
}
