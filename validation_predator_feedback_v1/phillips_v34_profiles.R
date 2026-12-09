# Inspect original 3-D saved fields, without using any predator outcomes.
# Aggregate only candidate coordinate/value tables, never emit individual grid cells.
# This is an admission/profile, interpretation requires source-code semantics.
d <- "v34_inputs"
dir.create("v34_profiles", showWarnings=FALSE)
files <- list.files(d,pattern="^3Dkrig_.*\\.rds$",full.names=TRUE)
stopifnot(length(files)==9)
# Preserve named data frame/matrix structure in a bounded recursion.
# For S4 objects use named slots, not class-specific methods or guesses.
collect <- function(x,path="root",level=0) {
  if (level>3) return(list())
  if (is.data.frame(x)) return(setNames(list(as.data.frame(x)),path))
  if (is.matrix(x)&&!is.null(colnames(x))) return(setNames(list(as.data.frame(x)),path))
  if (isS4(x)) {
    out <- list()
    for(n in slotNames(x)) out <- c(out,tryCatch(collect(slot(x,n),paste0(path,"@",n),level+1),error=function(e)list()))
    return(out)
  }
  if (is.list(x)&&length(x)<=40&&!is.null(names(x))) {
    out<-list()
    for(n in names(x)) out<-c(out,collect(x[[n]],paste0(path,"$",n),level+1))
    return(out)
  }
  list()
}
for (f in files) {
  x <- readRDS(f)
  id <- sub("\\.rds$","",basename(f))
  cat("V34_SCHEMA ",id,"\n",sep="")
  print(class(x)); print(names(x)); print(dim(x))
  # str of metadata only; arrays not printed in full.
  str(x,max.level=2,vec.len=1,list.len=20,give.attr=FALSE)
  t <- collect(x)
  if(!length(t)) {cat("V34_TABLE_STOP ",id," no named matrix/table\n");next}
  k<-0L
  for (nm in names(t)) {
    a<-t[[nm]];k<-k+1L
    cat("V34_TABLE ",id," ",nm," rows=",nrow(a)," cols=",ncol(a)," names=",paste(names(a),collapse="|"),"\n",sep="")
    if(nrow(a)<100||ncol(a)>60)next
    # Candidate depth coordinate is selected only by literal naming; retain
    # multiple candidates in the receipt rather than select using results.
    nn<-tolower(names(a))
    dc<-which(nn %in% c("z","depth","depth_m","depthmean","depth_mean","coord3","x3","z.coord","zcoord"))
    for(j in which(vapply(a,is.numeric,logical(1)))) {
      v<-a[[j]];w<-v[is.finite(v)]
      cat("V34_NUM ",id," ",nm," ",names(a)[j]," n=",length(w)," range=",if(length(w))paste(range(w),collapse=",") else "NA"," unique=",length(unique(w)),"\n",sep="")
    }
    for(j in dc) {
      z<-a[[j]];if(!is.numeric(z))next
      u<-sort(unique(z[is.finite(z)]));if(length(u)>150||length(u)<10)next
      # No selection of predictor by ecological direction. Profiles of all
      # named numeric non-coordinate columns. Linearized sums are diagnostics
      # for dB-valued columns; their semantics remain unadmitted until reviewed.
      vals<-which(vapply(a,is.numeric,logical(1)))
      vals<-setdiff(vals,j)
      rows<-list()
      for(h in vals) {
        v<-a[[h]]
        for(depth in u) {
          w<-v[which(z==depth & is.finite(v))]
          if(!length(w))next
          is_db_candidate<-all(w>=-180&w<=0)
          rows[[length(rows)+1L]]<-data.frame(field=id,table=nm,depth_name=names(a)[j],value_name=names(a)[h],depth=depth,n=length(w),min=min(w),max=max(w),mean=mean(w),sum=sum(w),sum_if_db=if(is_db_candidate)sum(10^(w/10))else NA_real_)
        }
      }
      if(length(rows))write.csv(do.call(rbind,rows),file.path("v34_profiles",paste0(id,"_table",k,"_depth",j,".csv")),row.names=FALSE)
    }
  }
}
cat("V34_PROFILE_FILES ",paste(list.files("v34_profiles"),collapse="|"),"\n",sep="")
