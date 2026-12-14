from pathlib import Path
import sys
import hashlib

# Compare the entire original signal corpus at printed precision. The
# world now has extra values, so the state hashes must change. The
# simulation, measurements and motor requests through the old cut must
# agree exactly. Separate tests check the hashes of new runs.
def compare(a,b):
    count=0
    digest=hashlib.sha256()
    changed=0
    with a.open("rb") as left,b.open("rb") as right:
        assert next(left)==next(right)
        for x,y in zip(left,right,strict=True):
            i,j,h,c=x.split(b" ",3)
            ii,jj,g,d=y.split(b" ",3)
            assert (i,j,c)==(ii,jj,d),(i,j)
            digest.update(c)
            changed+=h!=g
            count+=1
    print(count,"records matched, including physical poses and motor goals,",
          changed,"state hashes changed,",digest.hexdigest())
    return count


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    a,b,c,d=map(Path,sys.argv[1:])
    n=compare(a/"observations.csv",c/"observations.csv")
    n+=compare(b/"observations.csv",d/"observations.csv")
    assert n==124680
    print(n,"of",n,"from both earlier runs reproduced")
