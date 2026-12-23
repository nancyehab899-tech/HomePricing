# Real Estate Price Prediction

Model version: ridge-20261223T094247Z
Model SHA256: 80eddb51ca155214a87ca2df6b3bfb5af5934a877b0bd183d144a3347adaf565

## Data
Ames, Iowa, 2006-2010. Normal residential sales up to 4000 sq ft.
Training rows 1977, test rows 435. Target is sale price in USD.
Source: De Cock (2011), Ames Housing.
Features include location, area, rooms, type, age, garage, air, fireplaces and quality.
Age is valuation year minus year built. Training uses the sale year.

## Method
The latest sales are held out. Preprocessing and tuning use training folds only.
Models are checked for price decreases as area or quality rises.

## Active model results
Model: ridge
MAE: 16,542 USD
RMSE: 22,681 USD
CV MAE: 16,472 USD

## Residuals
By actual price:
~~~
price_band  count  mean_residual  mae_usd
        Q1    113        -8022.0  13331.1
        Q2    105         2173.8  12083.3
        Q3    111          582.2  16109.6
        Q4    106        16546.9  24835.8
~~~

By property type:
~~~
property_type  count  mean_residual  mae_usd
         1Fam    350         3454.7  17031.1
       2fmCon      9       -14723.4  14723.4
       Duplex     20         4585.0  16126.9
        Twnhs     14         3539.4  10696.1
       TwnhsE     42        -1846.0  15005.7
~~~

Highest-error locations:
~~~
neighborhood  count  mean_residual  mae_usd
     StoneBr      8        20792.6  26343.3
     Crawfor     11        20227.3  26134.9
     NridgHt     14         1308.6  25217.8
      Timber      7        -4842.6  24879.6
     NoRidge     13        -2305.7  23126.9
~~~

![Residuals](figures/residuals.png)

## Important features
MAE increase when a feature is shuffled, in USD.
~~~
        feature  mae_increase_usd
      area_sqft           19515.0
overall_quality           12360.0
      age_years            5583.0
   neighborhood            3928.0
  property_type            2431.0
~~~

## Deployment and monitoring
The web form uses FastAPI. MLflow tracks runs and model versions.
Drift requires two consecutive windows of 200 predictions.
Review scores before activation. Rollback uses a saved version.

## Limits
Prices are pooled historical sales, with no year-specific price adjustment.
The valuation year determines age only. Small locations have less training data.
Earlier revisions used the same held-out period.

## Candidate comparison
Candidate ridge-20261223T155452Z

~~~
             model target   cv_mae_usd                                                                                 params  worst_drop_area_usd  worst_drop_quality_usd  passes_rule      mae_usd     rmse_usd
 gradient_boosting    log 16394.117531                           {"learning_rate": 0.05, "max_depth": 2, "n_estimators": 800}                13362                       0        False 15727.313030 22153.627133
     random_forest    raw 16414.377418                                           {"max_features": 0.3, "min_samples_leaf": 1}                 4195                   11293        False 15567.693570 22941.958502
             ridge    log 16472.418367                                                                           {"alpha": 1}                    0                       0         True 16542.336815 22681.453285
             lasso    log 16472.454082                                                                       {"alpha": 3e-05}                    0                       0         True 16537.804533 22678.853109
            linear    log 16474.058869                                                                                     {}                    0                       0         True 16532.538035 22685.031389
monotonic_boosting    log 16582.471884 {"learning_rate": 0.02, "max_iter": 400, "max_leaf_nodes": 31, "min_samples_leaf": 10}                    0                       0         True 15798.173618 22683.092660
            median    raw 50411.421541                                                                                     {}                    0                       0        False 49449.735632 69636.796077
              mean    raw 51178.854382                                                                                     {}                    0                       0        False 51865.955875 68258.100883
~~~

## Monitoring simulation
- A. held-out replay: alerts none, latency p50/p95 (ms) [3.764950030017644, 4.030509956646711]
- B. area +30%: alerts ['drift:area_sqft'], latency p50/p95 (ms) [4.079349979292601, 5.641569994622841]
- C. simulated price +25%: alerts ['accuracy:mae'], latency p50/p95 (ms) [3.764950030017644, 4.030509956646711]
- No-drift false alarm rate: 0.0%

