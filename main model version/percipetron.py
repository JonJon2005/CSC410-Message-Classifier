import pandas as pd
import random 
import math as mt


df = pd.read_csv("urgency_dataset_expanded.csv")

# Validation 
def test_accuracy():
    false_positives_count = 0
    false_negatives_count = 0
    successes = 0
    for row in df.loc[testing_rows].itertuples(index=False):
        urgency_score = 0
        prediction = 0
        # Processing message into the words
        words = (row.message.translate(str.maketrans({".": "", "," : "", "!" : "", "?" : "", ";" : "", ":" : "", "[" : "", "]" : "", "\'" : "", "\"" : ""}))).lower().split(" ")

        for word in words:
            if (word == "a" or word == "the"):
                continue
            if word not in dictionary.keys():
                urgency_score += 0
            else:
                urgency_score += dictionary[word][1]/dictionary[word][2] * (mt.cos((dictionary[word][3]/dictionary[word][2]) * 2 * mt.pi) + 1)/(2 * (1 + mt.log(len(training_rows)/dictionary[word][4])))

        urgency_score = urgency_score/len(words)
        if (urgency_score >= threshold):
            prediction = 1

        fail = (prediction != row.urgent)
        if (fail):
            is_false_negative = (prediction == 0)
            
            if (is_false_negative):
                false_negatives_count += 1
            else: 
                false_positives_count += 1
        else:
            successes += 1
    return (false_positives_count/600, false_negatives_count/600, successes/600)


# Split between training data and testing data
testing_rows = []
training_rows = [i for i in range(0, 1800)]

for row in range(0, 600):
    attempt = random.randint(0, 1799)
    while (attempt in testing_rows):
        attempt = random.randint(0, 1799)
    testing_rows.append(attempt)
    training_rows.remove(attempt)


#Per epoch accuracies
accuracies = []

# Actual Objects we are training
dictionary = {}
threshold = 0 

for row in df.loc[training_rows].itertuples(index=False):
    urgency_score = 0
    prediction = 0
    # Processing message into the words
    words = (row.message.translate(str.maketrans({".": "", "," : "", "!" : "", "?" : "", ";" : "", ":" : "", "[" : "", "]" : "", "\'" : "", "\"" : ""}))).lower().split(" ")

    for word in words:
        if (word == "a" or word == "the"):
            continue
        if word not in dictionary.keys():
            # I forgot what 0 is (I think it does nothing lol, forgot to use it for something usefull), 1 is the percipetron score, 2 is percipetron shift count, 3 is amount of positive shift, 4 is the ammount of word occurances in the data
            dictionary[word] = (0, 0, 1, 0, 0)
        elif (dictionary[word][4] > 0):
            # Essentially standard percipetron score multiplied by my custom confidence score that both punishes inconsistently shifting words and rarely occuring words, make it in Desmos it is cool
            urgency_score += dictionary[word][1]/dictionary[word][2] * (mt.cos((dictionary[word][3]/dictionary[word][2]) * 2 * mt.pi) + 1)/(2 * (1 + mt.log(len(training_rows)/dictionary[word][4])))

    urgency_score = urgency_score/len(words)
    if (urgency_score >= threshold):
        prediction = 1

    # Word frequency correction
    for word in set(words):
        if (word == "a" or word == "the"):
            continue
        dictionary[word] = (dictionary[word][0], dictionary[word][1], dictionary[word][2], dictionary[word][3], dictionary[word][4] + 1)

    # Weight correction
    fail = (prediction != row.urgent)
    if (fail):
        is_false_negative = (prediction == 0)

        if (is_false_negative):
            threshold -= 1/len(training_rows)
            for word in words:
                if (word == "a" or word == "the"):
                    continue
                dictionary[word] = (dictionary[word][0], dictionary[word][1] + 1, dictionary[word][2] + 1, dictionary[word][3] + 1, dictionary[word][4])
        else:
            threshold += 1/len(training_rows)
            for word in words:
                if (word == "a" or word == "the"):
                    continue
                dictionary[word] = (dictionary[word][0], dictionary[word][1] - 1, dictionary[word][2] + 1, dictionary[word][3], dictionary[word][4])

accuracies.append(test_accuracy())



# Epoch bootstrap, repeating the training few more times
epoch_count = 10

for i in range(0, epoch_count):
    random.shuffle(training_rows)
    for row in df.loc[training_rows].itertuples(index=False):
        urgency_score = 0
        prediction = 0
        # Processing message into the words
        words = (row.message.translate(str.maketrans({".": "", "," : "", "!" : "", "?" : "", ";" : "", ":" : "", "[" : "", "]" : "", "\'" : "", "\"" : ""}))).lower().split(" ")

        for word in words:
            if (word == "a" or word == "the"):
                continue
            if word not in dictionary.keys():
                dictionary[word] = (0, 0, 1, 0, 0)
            elif (dictionary[word][4] > 0):
                urgency_score += dictionary[word][1]/dictionary[word][2] * (mt.cos((dictionary[word][3]/dictionary[word][2]) * 2 * mt.pi) + 1)/(2 * (1 + mt.log(len(training_rows)/dictionary[word][4])))

        urgency_score = urgency_score/len(words)
        if (urgency_score >= threshold):
            prediction = 1

        # Word frequency correction
        for word in set(words):
            if (word == "a" or word == "the"):
                continue
            dictionary[word] = (dictionary[word][0], dictionary[word][1], dictionary[word][2], dictionary[word][3], dictionary[word][4])

        # Weight correction
        fail = (prediction != row.urgent)
        if (fail):
            is_false_negative = (prediction == 0)

            if (is_false_negative):
                threshold -= 1/len(training_rows)
                for word in words:
                    if (word == "a" or word == "the"):
                        continue
                    dictionary[word] = (dictionary[word][0], dictionary[word][1] + 1, dictionary[word][2] + 1, dictionary[word][3] + 1, dictionary[word][4])
            else:
                threshold += 1/len(training_rows)
                for word in words:
                    if (word == "a" or word == "the"):
                        continue
                    dictionary[word] = (dictionary[word][0], dictionary[word][1] - 1, dictionary[word][2] + 1, dictionary[word][3], dictionary[word][4])
    
    accuracies.append(test_accuracy())




for i in range(0, epoch_count + 1):
    print(f"\n--------------------------\nEpoch {i + 1}:")
    print(f"False positives rate: {accuracies[i][0]}, False negatives rate: {accuracies[i][1]}, Success rate: {accuracies[i][2]}") 
    


